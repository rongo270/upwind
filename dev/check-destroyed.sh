#!/bin/bash
# check-destroyed.sh - AFTER `terraform destroy`: is REALLY nothing of ours left in AWS? The assignment asks to
# "run terraform destroy and verify that the resources were removed" - this asks AWS itself, kind by kind
# (not Terraform's notebook, which only knows what it remembers).
#
#   ./dev/check-destroyed.sh
#
#   Terraform's notebook     empty?
#   Servers                  EC2 servers, the server group, its template
#   Front door + network     the https door (CloudFront), the load balancer + its list, the NAT + its public
#                            address, the VPC (and all inside it)
#   Database                 RDS, its snapshots and kept backups, its settings + subnet group
#   Box + secrets            the Docker shelf (ECR), the app's password, the database's main password
#   Monitoring               alarms, dashboard, busiest-browsers rule, every log book with our name (also the
#                            robot's own), saved searches, the database-news rule + its permission, the outside
#                            robot + its program, layers and report bucket (the robot was dropped - the Free plan
#                            refused it - but a leftover from that try is still looked for)
#   Worldwide                the badges (IAM roles + the servers' instance profile)
#   Our tag                  anything else in Stockholm still carrying Project=mail-detector
# Only LOOKS - changes nothing. A question AWS couldn't answer counts as ✗, never as "nothing left".
# The account number is hidden (<account>), so the output is safe for a screenshot.
# Exit code: 0 = nothing left, 1 = something is left (or couldn't be checked).
#
# Uses: our-aws-site.sh, checklist-lines.sh

set -uo pipefail
DEV="$(cd "$(dirname "$0")" && pwd)"
source "$DEV/our-aws-site.sh"
source "$DEV/checklist-lines.sh"
require_aws_login
echo "Looking for anything of ours ($PROJECT) left in AWS ($AWS_REGION) ..."

# One kind of thing: asks AWS (a query that lists only OUR names) → ✓ "none left", or ✗ + what's left.
expect_none() {
  local what="$1"; shift
  local answer
  if ! answer="$("$@" --output text 2>&1)"; then
    failed "$what - AWS couldn't be asked: $(echo "$answer" | grep -v '^$' | head -1 | hide_account_number)"
    return
  fi
  answer="$(echo "$answer" | tr '\t' '\n' | grep -v -e '^$' -e '^None$' | hide_account_number)"
  if [ -z "$answer" ]; then
    passed "$what - none left"
  else
    failed "$what - STILL THERE:"
    echo "$answer" | while read -r name; do detail "$name"; done
  fi
}


heading "Terraform's notebook"
remembered="$(cd "$TERRAFORM_DIR" && terraform state list 2>/dev/null | grep -c .)"
if [ "$remembered" -eq 0 ]; then passed "empty - Terraform remembers nothing"
else failed "it still remembers $remembered things - run terraform destroy (in terraform/)"; fi


heading "Servers"
expect_none "servers (EC2)" aws ec2 describe-instances \
  --filters "Name=tag:Project,Values=$PROJECT" "Name=instance-state-name,Values=pending,running,shutting-down,stopping,stopped" \
  --query "Reservations[].Instances[].join(' ', [InstanceId, State.Name])"
expect_none "the server group (Auto Scaling)" aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names "$PROJECT-servers" --query 'AutoScalingGroups[].AutoScalingGroupName'
expect_none "the servers' template" aws ec2 describe-launch-templates \
  --filters "Name=launch-template-name,Values=$PROJECT-servers" --query 'LaunchTemplates[].LaunchTemplateName'


heading "Front door + network"
# CloudFront is worldwide (not in Stockholm), so AWS's tag search below can't see it - it is asked directly.
expect_none "the https door (CloudFront)" aws cloudfront list-distributions \
  --query "DistributionList.Items[?Comment=='$PROJECT'].join(' ', [Id, DomainName, Status])"
expect_none "the load balancer" aws elbv2 describe-load-balancers \
  --query "LoadBalancers[?LoadBalancerName=='$PROJECT'].LoadBalancerName"
expect_none "the load balancer's list of servers" aws elbv2 describe-target-groups \
  --query "TargetGroups[?starts_with(TargetGroupName, '$PROJECT')].TargetGroupName"
expect_none "the NAT (the servers' way out)" aws ec2 describe-nat-gateways \
  --filter "Name=tag:Project,Values=$PROJECT" "Name=state,Values=pending,available,deleting" \
  --query "NatGateways[].join(' ', [NatGatewayId, State])"
expect_none "the public address (Elastic IP)" aws ec2 describe-addresses \
  --filters "Name=tag:Project,Values=$PROJECT" --query 'Addresses[].PublicIp'
expect_none "the network (VPC - its subnets, guards and routes go with it)" aws ec2 describe-vpcs \
  --filters "Name=tag:Project,Values=$PROJECT" --query 'Vpcs[].VpcId'


heading "Database"
expect_none "the database (RDS)" aws rds describe-db-instances \
  --query "DBInstances[?DBInstanceIdentifier=='$PROJECT-database'].join(' ', [DBInstanceIdentifier, DBInstanceStatus])"
expect_none "its snapshots" aws rds describe-db-snapshots \
  --query "DBSnapshots[?DBInstanceIdentifier=='$PROJECT-database'].DBSnapshotIdentifier"
expect_none "its kept backups" aws rds describe-db-instance-automated-backups \
  --query "DBInstanceAutomatedBackups[?DBInstanceIdentifier=='$PROJECT-database'].DBInstanceIdentifier"
expect_none "its settings (parameter group)" aws rds describe-db-parameter-groups \
  --query "DBParameterGroups[?starts_with(DBParameterGroupName, '$PROJECT')].DBParameterGroupName"
expect_none "its subnet group" aws rds describe-db-subnet-groups \
  --query "DBSubnetGroups[?starts_with(DBSubnetGroupName, '$PROJECT')].DBSubnetGroupName"


heading "Box + secrets"
expect_none "the Docker shelf (ECR)" aws ecr describe-repositories \
  --query "repositories[?repositoryName=='$PROJECT'].repositoryName"
expect_none "the app's database password (Secrets Manager)" aws secretsmanager list-secrets \
  --query "SecretList[?starts_with(Name, '$PROJECT/')].Name"
expect_none "the database's main password (kept by AWS)" aws secretsmanager list-secrets \
  --query "SecretList[?starts_with(Name, 'rds!') && contains(to_string(Tags), '$PROJECT-database')].Name"


heading "Monitoring"
expect_none "alarms" aws cloudwatch describe-alarms --alarm-name-prefix "$PROJECT-" --query 'MetricAlarms[].AlarmName'
expect_none "the dashboard" aws cloudwatch list-dashboards --dashboard-name-prefix "$PROJECT" \
  --query 'DashboardEntries[].DashboardName'
expect_none "the busiest-browsers rule (Contributor Insights)" aws cloudwatch describe-insight-rules \
  --query "InsightRules[?starts_with(Name, '$PROJECT')].Name"
expect_none "log books with our name (ours, the database's, AWS's news, the robot's own)" aws logs describe-log-groups \
  --log-group-name-pattern "$PROJECT" --query 'logGroups[].logGroupName'
expect_none "saved searches (Logs Insights)" aws logs describe-query-definitions \
  --query-definition-name-prefix "$PROJECT/" --query 'queryDefinitions[].name'
expect_none "the database-news rule (EventBridge)" aws events list-rules --name-prefix "$PROJECT" --query 'Rules[].Name'
expect_none "its permission to write into a log book" aws logs describe-resource-policies \
  --query "resourcePolicies[?contains(policyName, '$PROJECT')].policyName"
expect_none "the outside robot (Synthetics)" aws synthetics describe-canaries \
  --query "Canaries[?starts_with(Name, '$PROJECT')].Name"
expect_none "the robot's program (Lambda)" aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'cwsyn-$PROJECT')].FunctionName"
expect_none "the robot's layers (Lambda)" aws lambda list-layers \
  --query "Layers[?starts_with(LayerName, 'cwsyn-$PROJECT')].LayerName"
expect_none "the robot's report bucket (S3)" aws s3api list-buckets \
  --query "Buckets[?starts_with(Name, '$PROJECT-')].Name"


heading "Worldwide"
expect_none "the badges (IAM roles)" aws iam list-roles --query "Roles[?starts_with(RoleName, '$PROJECT')].RoleName"
expect_none "the servers' badge holder (instance profile)" aws iam list-instance-profiles \
  --query "InstanceProfiles[?starts_with(InstanceProfileName, '$PROJECT')].InstanceProfileName"


heading "Our tag"
if ! tagged="$(aws resourcegroupstaggingapi get-resources --tag-filters "Key=Project,Values=$PROJECT" \
    --query 'ResourceTagMappingList[].ResourceARN' --output text 2>&1)"; then
  warned "AWS's tag search couldn't be asked: $(echo "$tagged" | grep -v '^$' | head -1 | hide_account_number)"
else
  tagged="$(echo "$tagged" | tr '\t' '\n' | grep -v -e '^$' -e '^None$' | hide_account_number)"
  if [ -z "$tagged" ]; then
    passed "nothing in $AWS_REGION carries the tag Project=$PROJECT"
  else
    # The tag search can still list a just-deleted thing for a while - the direct checks above are the real answer.
    warned "AWS's tag search still lists $(echo "$tagged" | grep -c .) (it can lag behind a delete - run again in ~15 minutes):"
    echo "$tagged" | while read -r arn; do detail "$arn"; done
  fi
fi

if checklist_result; then
  echo "Nothing of ours is left in AWS."
else
  echo "Just destroyed? A few things take some minutes to disappear - run this again in 5 minutes."
  exit 1
fi
