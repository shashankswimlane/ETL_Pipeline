import os
import zipfile
import io
import boto3

# Use settings from our Clean Architecture config layer
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src.config.settings import settings

# Zero Hardcoding for Deployment Script Parameters
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', 'test')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', 'test')
QUEUE_URL = os.getenv('QUEUE_URL', f"{settings.AWS_ENDPOINT_URL}/000000000000/youtube-etl-queue")
ROLE_NAME = os.getenv('ROLE_NAME', 'etl-lambda-role')
FUNCTION_NAME = os.getenv('FUNCTION_NAME', 'youtube-etl-processor')
RUNTIME = os.getenv('LAMBDA_RUNTIME', 'python3.12')
HANDLER = os.getenv('LAMBDA_HANDLER', 'src.interfaces.lambda_handler.lambda_handler')

# Connect to local stack using settings
boto_kwargs = {
    'endpoint_url': settings.AWS_ENDPOINT_URL,
    'aws_access_key_id': AWS_ACCESS_KEY_ID,
    'aws_secret_access_key': AWS_SECRET_ACCESS_KEY,
    'region_name': settings.AWS_DEFAULT_REGION
}

s3 = boto3.client('s3', **boto_kwargs)
sqs = boto3.client('sqs', **boto_kwargs)
lambda_client = boto3.client('lambda', **boto_kwargs)
iam = boto3.client('iam', **boto_kwargs)

def deploy():
    print("Starting deployment of ETL processor following Clean Architecture...")
    
    # 1. Package Lambda Function (src/ directory) + site-packages together into a single ZIP file
    print("Packaging src/ module and python site-packages...")
    lambda_zip = io.BytesIO()
    
    with zipfile.ZipFile(lambda_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Write the entire src/ directory to the ZIP
        src_dir = "src"
        if os.path.exists(src_dir):
            for root, dirs, files in os.walk(src_dir):
                for file in files:
                    if file.endswith('.py'):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, ".")
                        zf.write(full_path, rel_path)
            print("  - Successfully packaged src/ directory.")
        else:
            print("  - Error: src/ directory not found!")
            return
        
        # Write all dependencies from the site-packages directory
        site_packages_dir = "temp_packages"
        if os.path.exists(site_packages_dir):
            for root, dirs, files in os.walk(site_packages_dir):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, site_packages_dir)
                    zf.write(full_path, rel_path)
            print("  - Successfully packaged dependencies.")
        else:
            print("  - Warning: site-packages directory not found!")
            
    lambda_zip.seek(0)
    lambda_zip_bytes = lambda_zip.read()
    print(f"  - Package size: {len(lambda_zip_bytes) / (1024*1024):.2f} MB")
    
    # 2. Create IAM Role for Lambda (if not exists)
    try:
        role_resp = iam.create_role(
            RoleName=ROLE_NAME,
            AssumeRolePolicyDocument='''{
                "Version": "2012-10-17",
                "Statement": [{
                    "Action": "sts:AssumeRole",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Effect": "Allow"
                }]
            }'''
        )
        role_arn = role_resp['Role']['Arn']
    except Exception:
        role_arn = iam.get_role(RoleName=ROLE_NAME)['Role']['Arn']
    
    # 3. Create or Update Lambda Function
    print(f"Deploying Lambda Function '{FUNCTION_NAME}'...")
    
    try:
        lambda_client.delete_function(FunctionName=FUNCTION_NAME)
        print("  - Deleted existing Lambda function.")
    except Exception:
        pass
        
    create_resp = lambda_client.create_function(
        FunctionName=FUNCTION_NAME,
        Runtime=RUNTIME,
        Role=role_arn,
        Handler=HANDLER,
        Code={'ZipFile': lambda_zip_bytes},
        Timeout=120,
        MemorySize=512
    )
    function_arn = create_resp['FunctionArn']
    print(f"Lambda Function deployed: {function_arn}")
    
    # 4. Connect SQS to Lambda (Event Source Mapping)
    print("Mapping SQS to Lambda...")
    queue_attrs = sqs.get_queue_attributes(QueueUrl=QUEUE_URL, AttributeNames=['QueueArn'])
    queue_arn = queue_attrs['Attributes']['QueueArn']
    
    # List existing mappings to avoid duplicate mapping error
    mappings = lambda_client.list_event_source_mappings(
        EventSourceArn=queue_arn,
        FunctionName=FUNCTION_NAME
    )
    
    for m in mappings.get('EventSourceMappings', []):
        lambda_client.delete_event_source_mapping(UUID=m['UUID'])
        print(f"  - Cleaned up old event source mapping {m['UUID']}")
        
    lambda_client.create_event_source_mapping(
        EventSourceArn=queue_arn,
        FunctionName=FUNCTION_NAME,
        Enabled=True,
        BatchSize=1
    )
    print(f"Connected SQS ({queue_arn}) -> Lambda ({FUNCTION_NAME})")
    print("All systems deployed and connected successfully!")

if __name__ == '__main__':
    deploy()
