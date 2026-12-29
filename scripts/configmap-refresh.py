"""Compare projected files and environment variables. Preview by default."""
import argparse
import json
import subprocess
import time
from datetime import datetime, timezone

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply", action="store_true", help="temporarily change both keys and restart log-output twice")
args = parser.parse_args()
original = {"information.txt": "this text is from file", "MESSAGE": "hello world"}
changed = {"information.txt": "updated file", "MESSAGE": "updated environment"}
name = "log-output-config"

def run(*cmd):
    return subprocess.check_output(cmd, text=True, timeout=145).rstrip("\n")

def k(*cmd):
    return run("kubectl", "--context", "k3d-dwk", "-n", "exercises", "--request-timeout=135s", *cmd)

def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def cm():
    return json.loads(k("get", "configmap", name, "-o", "json"))

def update(old, new):
    ops = [{"op":"test","path":"/metadata/uid","value":uid},
           {"op":"test","path":"/data","value":old},
           {"op":"replace","path":"/data","value":new}]
    print(k("patch","configmap",name,"--type=json","-p",json.dumps(ops)), new)

def reader():
    items = json.loads(k("get","pods","-l","app=log-output","-o","json"))["items"]
    pods = [p for p in items if not p["metadata"].get("deletionTimestamp")]
    check(len(pods)==1,"Expected one active Log Output Pod")
    pod = pods[0]
    c = next(x for x in pod["status"]["containerStatuses"] if x["name"]=="log-reader")
    check(c["ready"] and c["image"].split("/")[-1]=="log-reader:2.5","Check Reader version/readiness")
    return (pod["metadata"]["name"],pod["metadata"]["uid"],c["containerID"],c["restartCount"])

def observe(label, file, message):
    start = time.monotonic()
    print("\n", label, datetime.now(timezone.utc).isoformat())
    pod = reader()
    print("Pod, UID, Reader ID, restarts:", *pod)
    prefix = ["file content: "+file,"env variable: MESSAGE="+message]
    previous = None
    while True:
        body = run("curl","--noproxy","*","--max-time","5","-fsS","http://127.0.0.1:8081/")
        lines = body.splitlines()
        if lines[:2] != previous:
            print(f"Observed at +{time.monotonic()-start:.1f}s\n{body}")
            previous = lines[:2]
        if lines[:2]==prefix and len(lines)==4 and lines[-1].startswith("Ping / Pongs: "):
            break
        check(time.monotonic()-start < 180,"Timed out waiting for expected HTTP output")
        time.sleep(3)
    target = k("exec",pod[0],"-c","log-reader","--","readlink","/etc/log-output/..data")
    print("..data ->",target)
    check(reader()==pod,"Reader changed during observation")
    return pod,target

def restart():
    print(k("rollout","restart","deployment/log-output"))
    print(k("rollout","status","deployment/log-output","--timeout=120s"))

def main():
    global uid
    config = cm()
    uid = config["metadata"]["uid"]
    check(config.get("data")==original,"Unexpected ConfigMap. Inspect before continuing.")
    first,link = observe("Baseline",original["information.txt"],original["MESSAGE"])
    if not args.apply:
        print("Preview OK. No changes.")
        return
    attempted_restart = False
    try:
        update(original,changed)
        current,newlink = observe("Projected update",changed["information.txt"],original["MESSAGE"])
        check(current==first and newlink!=link,"Expected unchanged Reader and new projection")
        print("PASS: file changed with the same Pod, container and MESSAGE")
        attempted_restart = True
        restart()
        second,_ = observe("Replacement",changed["information.txt"],changed["MESSAGE"])
        check(second[1]!=first[1],"Expected replacement Pod")
        print("PASS: new Pod received updated MESSAGE")
    finally:
        live = cm()
        check(live["metadata"]["uid"]==uid,"ConfigMap replaced externally. Inspect manually.")
        if live.get("data")==changed:
            update(changed,original)
        else:
            check(live.get("data")==original,"Concurrent edit detected. Inspect manually.")
        if attempted_restart or reader()!=first:
            restart()
        observe("Restored",original["information.txt"],original["MESSAGE"])
        check(cm()["data"]==original,"Check restored ConfigMap")
        print("PASS: original settings restored")

if __name__=="__main__":
    try:
        main()
    except (RuntimeError, subprocess.SubprocessError, KeyError, StopIteration, ValueError, KeyboardInterrupt) as exc:
        raise SystemExit(f"STOP: {exc!r}. Verify ConfigMap and Deployment before retrying.")
