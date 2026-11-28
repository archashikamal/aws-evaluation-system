# Deploying to AWS

Target setup: **React build on S3 static hosting** → **API Gateway HTTP API** (`{proxy+}`) → **Lambda** (FastAPI via Mangum) → **Bedrock** and **S3**.

> These steps have **not been run against a real AWS account** from this repo. The Lambda handler and the zip build are tested locally; the AWS commands below are the standard way to do it. Replace every `<PLACEHOLDER>`, and check the AWS console after each step.

## Read this first: three limits that affect the demo

1. **SQLite on Lambda is temporary.** Lambda's disk is read-only except `/tmp`, and `/tmp` is erased whenever Lambda replaces the container (idle time, redeploy, scale-out). Each concurrent container also has its **own separate** database, so two requests can see different data. For anything beyond a short demo, run the backend locally or switch to a real database (RDS, Aurora Serverless, DynamoDB).
   - Demo workaround: set `SEED_DEMO_DATA=true` (the sample question is re-added on every cold start) and reserve concurrency at 1 so only one container (one database) exists. Data is still lost when that container is recycled.
2. **API Gateway HTTP APIs time out after 30 seconds.** That is a hard limit, so a Lambda timeout of 60 s would never be reached. Set the Lambda timeout to **30 s**. If a Bedrock evaluation takes longer, the browser gets a 503/504 even though Lambda may keep running. (A 60 s timeout would only help with a REST API instead of an HTTP API, or an asynchronous design; see Future work in the README.)
3. **Uploads are effectively limited to about 4 MB on Lambda**, not the 5 MB the app allows. Lambda accepts a request of at most 6 MB, and API Gateway sends file uploads as base64, which adds about 33%. Typed answers are unaffected.

Also: S3 static website hosting serves over **HTTP only** and needs a **publicly readable** bucket. That is fine for a demo with non-sensitive files. For HTTPS and a private bucket, put CloudFront in front (see Future work).

## 0. Prerequisites

- AWS CLI installed and configured (`aws configure`) with a user or role that can create IAM roles, Lambda, API Gateway and S3 resources.
- Pick one region and use it everywhere (examples use `us-east-1`).
- **Bedrock model access:** in the Bedrock console go to *Model access* and enable the model you will use. Note its **model ID** (for example an Anthropic model; some models require an *inference profile* ID such as `us.…`).
- Python 3.12 locally is easiest, since the Lambda runtime is Python 3.12.

## 1. Create the S3 buckets

You need two buckets (names are global, so choose unique ones):

- `<UPLOADS_BUCKET>`: private; stores uploaded answer files. Keep *Block all public access* **on**.
- `<WEBSITE_BUCKET>`: public; hosts the React build (step 6).

```bash
aws s3api create-bucket --bucket <UPLOADS_BUCKET> --region us-east-1
aws s3api create-bucket --bucket <WEBSITE_BUCKET> --region us-east-1
```

(Outside `us-east-1` add `--create-bucket-configuration LocationConstraint=<REGION>`.)

## 2. Build the Lambda package

```bash
cd backend
python build_lambda.py        # creates backend/build/lambda.zip (~13 MB)
```

The script downloads Linux wheels, so it works from Windows or macOS. It leaves out `boto3` (already on Lambda), `.env` and local databases.

## 3. Create the IAM role

Create `trust-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "lambda.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

Create `permissions.json` (replace the placeholders). `bedrock:InvokeModel` is the permission the Converse API needs:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BedrockConverse",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/<MODEL_ID>",
        "arn:aws:bedrock:<REGION>:<ACCOUNT_ID>:inference-profile/<PROFILE_ID_IF_USED>"
      ]
    },
    {
      "Sid": "UploadAnswerFiles",
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::<UPLOADS_BUCKET>/submissions/*"
    }
  ]
}
```

If you use a plain model ID (not an inference profile) you can delete the `inference-profile` line. If a call fails with `AccessDeniedException`, the error message names the exact ARN that was denied; add it.

```bash
aws iam create-role --role-name answerlens-lambda-role --assume-role-policy-document file://trust-policy.json
aws iam attach-role-policy --role-name answerlens-lambda-role --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam put-role-policy --role-name answerlens-lambda-role --policy-name answerlens-access --policy-document file://permissions.json
```

The role grants access, so **no AWS keys go in the code or the Lambda environment**. Wait about 10 seconds for the role to become usable.

## 4. Create the Lambda function

```bash
aws lambda create-function \
  --function-name answerlens-api \
  --runtime python3.12 --architectures x86_64 \
  --handler lambda_handler.handler \
  --role arn:aws:iam::<ACCOUNT_ID>:role/answerlens-lambda-role \
  --timeout 30 --memory-size 1024 \
  --zip-file fileb://backend/build/lambda.zip
```

Set the environment variables (do **not** set `AWS_REGION`; Lambda provides it automatically and rejects it as reserved):

```bash
aws lambda update-function-configuration --function-name answerlens-api \
  --environment "Variables={BEDROCK_MODEL_ID=<MODEL_ID>,S3_BUCKET=<UPLOADS_BUCKET>,CORS_ORIGINS=http://<WEBSITE_BUCKET>.s3-website-us-east-1.amazonaws.com,SEED_DEMO_DATA=true,USE_MOCK_BEDROCK=false}"
```

- `CORS_ORIGINS`: the exact origin of your website bucket (no trailing slash). Check the real URL under the bucket's *Properties → Static website hosting*; some regions use `s3-website.<region>` with a dot.
- To try the app **without Bedrock**, set `USE_MOCK_BEDROCK=true` (fake keyword-based marks).
- Optional demo setting for a single database: `aws lambda put-function-concurrency --function-name answerlens-api --reserved-concurrent-executions 1`

Quick test (should return `{"status":"ok"}` inside a 200 response):

```bash
aws lambda invoke --function-name answerlens-api --cli-binary-format raw-in-base64-out \
  --payload '{"version":"2.0","rawPath":"/health","rawQueryString":"","headers":{},"requestContext":{"http":{"method":"GET","path":"/health","protocol":"HTTP/1.1","sourceIp":"1.1.1.1"}},"isBase64Encoded":false}' out.json
```

## 5. Create the API Gateway HTTP API

```bash
# 1. The API, with CORS handled at the gateway
aws apigatewayv2 create-api --name answerlens-api --protocol-type HTTP \
  --cors-configuration "AllowOrigins=http://<WEBSITE_BUCKET>.s3-website-us-east-1.amazonaws.com,AllowMethods=GET,POST,PUT,OPTIONS,AllowHeaders=content-type,authorization,MaxAge=3600"
# note the ApiId and ApiEndpoint in the output

# 2. Lambda proxy integration (payload format 2.0, which Mangum supports)
aws apigatewayv2 create-integration --api-id <API_ID> --integration-type AWS_PROXY \
  --integration-uri arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:answerlens-api \
  --payload-format-version 2.0 --timeout-in-millis 30000
# note the IntegrationId

# 3. Send every path to Lambda with a {proxy+} route
aws apigatewayv2 create-route --api-id <API_ID> --route-key "ANY /{proxy+}" --target integrations/<INTEGRATION_ID>

# 4. Default stage that deploys automatically
aws apigatewayv2 create-stage --api-id <API_ID> --stage-name '$default' --auto-deploy

# 5. Allow API Gateway to call the function
aws lambda add-permission --function-name answerlens-api --statement-id apigw-invoke \
  --action lambda:InvokeFunction --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:us-east-1:<ACCOUNT_ID>:<API_ID>/*/*/{proxy+}"
```

The API URL is `https://<API_ID>.execute-api.us-east-1.amazonaws.com`. Test it:

```bash
curl https://<API_ID>.execute-api.us-east-1.amazonaws.com/health
curl https://<API_ID>.execute-api.us-east-1.amazonaws.com/questions
```

Notes:
- `{proxy+}` does not match the bare root path `/`; the app has no root route, so this doesn't matter.
- CORS is configured in two places (API Gateway, and the app via `CORS_ORIGINS`). API Gateway answers the browser's preflight requests; keeping both set to the same origin avoids surprises.
- Each frontend page still talks to the API with the same paths as local development (`/questions`, `/evaluations/...`).

## 6. Deploy the React build to S3

1. Build with the API URL baked in (Vite reads `VITE_API_URL` at build time):

   ```bash
   cd frontend
   # Windows PowerShell:  $env:VITE_API_URL="https://<API_ID>.execute-api.us-east-1.amazonaws.com"
   # macOS/Linux:         export VITE_API_URL=https://<API_ID>.execute-api.us-east-1.amazonaws.com
   npm install
   npm run build
   ```

2. Turn on static website hosting. The **error document must also be `index.html`**, otherwise refreshing a page like `/dashboard` returns an error (React Router handles those routes in the browser):

   ```bash
   aws s3 website s3://<WEBSITE_BUCKET>/ --index-document index.html --error-document index.html
   ```

3. Allow public reads (a website bucket must be public). Turn off *Block public access* for **this bucket only**, then attach `website-policy.json`:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": "*",
       "Action": "s3:GetObject",
       "Resource": "arn:aws:s3:::<WEBSITE_BUCKET>/*"
     }]
   }
   ```

   ```bash
   aws s3api put-public-access-block --bucket <WEBSITE_BUCKET> --public-access-block-configuration BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false
   aws s3api put-bucket-policy --bucket <WEBSITE_BUCKET> --policy file://website-policy.json
   ```

4. Upload the build and open the website URL:

   ```bash
   aws s3 sync frontend/dist s3://<WEBSITE_BUCKET>/ --delete
   ```

   `http://<WEBSITE_BUCKET>.s3-website-us-east-1.amazonaws.com`

## 7. Check the whole flow

1. Open the website URL, go to **Questions** and answer the sample question.
2. If the question list is empty, Lambda has a fresh database: set `SEED_DEMO_DATA=true`, or create one with `POST /questions`.
3. If something fails, look at **CloudWatch Logs** for the `/aws/lambda/answerlens-api` log group.

Common problems:

| Symptom | Likely cause |
|---|---|
| Browser console shows a CORS error | The website origin differs from the one in API Gateway CORS or `CORS_ORIGINS` (check `http` vs `https`, trailing slash, region in URL) |
| 502 "AI service unavailable" | Model access not enabled, wrong `BEDROCK_MODEL_ID`, or the IAM resource ARN doesn't match |
| 503/504 on evaluate | The evaluation exceeded 30 s |
| Data keeps disappearing | SQLite in `/tmp` (see the limits above) |
| Upload fails for a 4–5 MB file | Lambda's 6 MB request limit (see above) |

## Updating and cleaning up

```bash
# Redeploy backend code
cd backend && python build_lambda.py && cd ..
aws lambda update-function-code --function-name answerlens-api --zip-file fileb://backend/build/lambda.zip

# Redeploy frontend
aws s3 sync frontend/dist s3://<WEBSITE_BUCKET>/ --delete
```

To remove everything: delete the API, the Lambda function, the IAM role, and empty and delete both buckets.
