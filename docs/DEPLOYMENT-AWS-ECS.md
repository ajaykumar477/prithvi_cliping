# Private AWS deployment

The application is a Python/FastAPI service intended to run locally. It is not a
Node.js project and has no `package.json`; Amplify's `npm install` build step
cannot build or run it. Do not add a placeholder `package.json`. Use the Docker
image and private ECS/Fargate stack in `deploy/ecs-private.yml` instead.

## Prerequisites

- An AWS VPC with at least two private subnets in distinct Availability Zones.
- NAT egress from those subnets so tasks can pull the image and download video
  and speech-recognition models. Keep the tasks and load balancer off public IPs.
- A trusted client CIDR that can reach the internal load balancer. Restrict it
  to the networks that should use the app.
- Docker with Buildx, AWS CLI credentials for the target account/region, and
  permission to use ECR, CloudFormation, ECS, EFS, EC2 networking, IAM, and
  CloudWatch Logs.

## Build and publish the image

Create an ECR repository, then authenticate and publish an x86_64 image. Replace
the placeholders with the repository URI, AWS region, and a unique image tag:

```sh
# Skip this if the repository already exists.
aws ecr create-repository --repository-name prithvi-clipping
aws ecr get-login-password --region <region> \
  | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com
docker buildx build --platform linux/amd64 \
  -t <account-id>.dkr.ecr.<region>.amazonaws.com/prithvi-clipping:<tag> --push .
```

## Create or update the private service

Deploy `deploy/ecs-private.yml` as a CloudFormation stack, passing the VPC ID,
two private subnet IDs in distinct AZs, a
trusted client CIDR, and the full ECR image URI including the tag. The stack
creates an internal HTTP load balancer, one Fargate task, encrypted EFS storage
with automatic backups, and CloudWatch logs. Permit outbound HTTPS through NAT;
the service needs it to download models and fetch remote videos.

For example:

```sh
aws cloudformation deploy \
  --template-file deploy/ecs-private.yml \
  --stack-name prithvi-clipping-production \
  --region <region> \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
    VpcId=<vpc-id> \
  PrivateSubnetA=<subnet-a> \
  PrivateSubnetB=<subnet-b> \
    TrustedClientCidr=<trusted-private-cidr> \
    ContainerImage=<account-id>.dkr.ecr.<region>.amazonaws.com/prithvi-clipping:<tag>
```

The load balancer is internal and its security group permits port 80 only from
`TrustedClientCidr`. Use a private VPN or other trusted network to reach it.
For untrusted private networks, terminate TLS at an internal HTTPS listener
before exposing the app.

The task is deliberately single-instance: job progress is held in process
memory, while uploaded videos and clip history use EFS. The first model
download can make startup/use slower; the model cache is kept on EFS. EFS is
retained if the stack is deleted, so delete it separately only after backing
up or intentionally discarding the application data.

Upload a new image with a new tag and update the stack's `ContainerImage` to
redeploy. This document and template do not deploy anything automatically.
