#!/usr/bin/env python3
"""Create demo AWS resources for costctl sample output generation."""
import boto3
import json
import time

REGION = "ap-southeast-2"
ec2 = boto3.client("ec2", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

def get_latest_amazon_linux_ami():
    resp = ec2.describe_images(
        Owners=["amazon"],
        Filters=[
            {"Name": "name", "Values": ["al2023-ami-*-x86_64"]},
            {"Name": "state", "Values": ["available"]},
        ],
    )
    images = sorted(resp["Images"], key=lambda x: x["CreationDate"], reverse=True)
    return images[0]["ImageId"]

def create_ec2_instances():
    print("Finding latest Amazon Linux 2023 AMI...")
    ami_id = get_latest_amazon_linux_ami()
    print(f"  AMI: {ami_id}")

    print("Launching EC2 instances...")
    # Instance 1: HealthBot dev
    r1 = ec2.run_instances(
        ImageId=ami_id, MinCount=1, MaxCount=1, InstanceType="t3.micro",
        TagSpecifications=[{"ResourceType": "instance", "Tags": [
            {"Key": "Application", "Value": "HealthBot"},
            {"Key": "Environment", "Value": "dev"},
            {"Key": "Owner", "Value": "Hung_admin"},
            {"Key": "purpose", "Value": "practice"},
        ]}],
    )
    iid1 = r1["Instances"][0]["InstanceId"]
    print(f"  Launched: {iid1} (Application=HealthBot, Environment=dev)")

    # Instance 2: HealthBot staging — missing Owner tag intentionally
    r2 = ec2.run_instances(
        ImageId=ami_id, MinCount=1, MaxCount=1, InstanceType="t3.micro",
        TagSpecifications=[{"ResourceType": "instance", "Tags": [
            {"Key": "Application", "Value": "HealthBot"},
            {"Key": "Environment", "Value": "staging"},
            {"Key": "purpose", "Value": "practice"},
        ]}],
    )
    iid2 = r2["Instances"][0]["InstanceId"]
    print(f"  Launched: {iid2} (Application=HealthBot, Environment=staging, no Owner)")

    # Instance 3: no Application tag — for missing-tag demo
    r3 = ec2.run_instances(
        ImageId=ami_id, MinCount=1, MaxCount=1, InstanceType="t3.micro",
        TagSpecifications=[{"ResourceType": "instance", "Tags": [
            {"Key": "Environment", "Value": "dev"},
            {"Key": "Owner", "Value": "Hung_admin"},
            {"Key": "purpose", "Value": "practice"},
        ]}],
    )
    iid3 = r3["Instances"][0]["InstanceId"]
    print(f"  Launched: {iid3} (Environment=dev, no Application tag)")

    return [iid1, iid2, iid3]

def create_s3_bucket():
    bucket_name = f"hung-costctl-demo-355421126938"
    print(f"Creating S3 bucket: {bucket_name}")
    try:
        s3.create_bucket(
            Bucket=bucket_name,
            CreateBucketConfiguration={"LocationConstraint": REGION},
        )
        s3.put_bucket_tagging(Bucket=bucket_name, Tagging={"TagSet": [
            {"Key": "Application", "Value": "HealthBot"},
            {"Key": "Environment", "Value": "dev"},
            {"Key": "Owner", "Value": "Hung_admin"},
        ]})
        print(f"  Created: {bucket_name}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"  Already exists: {bucket_name}")
    return bucket_name

def create_ebs_volumes():
    print("Creating EBS volumes...")
    v1 = ec2.create_volume(
        Size=10, VolumeType="gp2", AvailabilityZone=f"{REGION}a",
        TagSpecifications=[{"ResourceType": "volume", "Tags": [
            {"Key": "Application", "Value": "HealthBot"},
            {"Key": "Environment", "Value": "dev"},
            {"Key": "purpose", "Value": "practice"},
            {"Key": "Owner", "Value": "Hung_admin"},
        ]}],
    )
    vid1 = v1["VolumeId"]
    print(f"  Created: {vid1} (gp2, 10GB, Application=HealthBot)")

    v2 = ec2.create_volume(
        Size=20, VolumeType="gp2", AvailabilityZone=f"{REGION}a",
        TagSpecifications=[{"ResourceType": "volume", "Tags": [
            {"Key": "Application", "Value": "HealthBot"},
            {"Key": "Environment", "Value": "staging"},
            {"Key": "purpose", "Value": "practice"},
        ]}],
    )
    vid2 = v2["VolumeId"]
    print(f"  Created: {vid2} (gp2, 20GB, Application=HealthBot, no Owner)")

    return [vid1, vid2]

if __name__ == "__main__":
    print("=" * 60)
    print("Setting up demo resources in", REGION)
    print("=" * 60)

    instance_ids = create_ec2_instances()
    bucket_name = create_s3_bucket()
    volume_ids = create_ebs_volumes()

    print("\n" + "=" * 60)
    print("Resources created:")
    print(f"  EC2: {instance_ids}")
    print(f"  S3:  {bucket_name}")
    print(f"  EBS: {volume_ids}")
    print("\nWaiting 15s for instances to reach 'running' state...")
    time.sleep(15)
    print("Done. Now run: python scripts/capture_outputs.py")
