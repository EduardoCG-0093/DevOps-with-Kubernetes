# Shared by cluster-start.sh and cluster-health.sh. Override per invocation
# during migration, e.g. EXERCISES_NAMESPACE=default bash scripts/cluster-health.sh
EXERCISES_NAMESPACE=${EXERCISES_NAMESPACE:-exercises}
PROJECT_NAMESPACE=${PROJECT_NAMESPACE:-default}

deployments=(ping-pong log-output todo-backend todo-app)
declare -A app_namespace=(
    [ping-pong]="$EXERCISES_NAMESPACE"
    [log-output]="$EXERCISES_NAMESPACE"
    [todo-backend]="$PROJECT_NAMESPACE"
    [todo-app]="$PROJECT_NAMESPACE"
)
