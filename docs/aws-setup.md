# AWS Setup (about 10 minutes)

ReturnIQ uses two AWS services for real work:

| Service | What it does in ReturnIQ |
|---|---|
| **Amazon Bedrock** (`converse` API) | Reads Urdu, Roman Urdu and English complaints and extracts a schema-validated JSON record (category, order ref, variants, requested resolution). Phone numbers are masked before the text is sent. |
| **Amazon S3** | Stores customer evidence (damage photos, voice notes) in a private bucket with server-side encryption. Staff download it only through the authenticated, shop-scoped API. |

If either is not configured, the app keeps working with a clearly labelled local fallback.

## 1. Bedrock
1. AWS Console, region **us-east-1 (N. Virginia)**.
2. Open **Amazon Bedrock → Model catalog**, pick **Amazon Nova Lite** and open it once in the playground to confirm it is available on the account.
3. Default model ID: `us.amazon.nova-lite-v1:0` (cheap: fractions of a cent per complaint). Any Bedrock chat model that supports `converse` works.

## 2. S3 bucket
1. **S3 → Create bucket**, name e.g. `returniq-evidence-<yourname>`, region us-east-1.
2. Keep **Block all public access** ON. Default encryption SSE-S3 is fine.

## 3. IAM user for the app
1. **IAM → Users → Create user** `returniq-app` (no console access).
2. Attach an inline policy (replace the bucket name):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:Converse"], "Resource": "*"},
    {"Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"], "Resource": "arn:aws:s3:::returniq-evidence-<yourname>/*"}
  ]
}
```
3. **Security credentials → Create access key** (type: application running outside AWS).

## 4. Configure ReturnIQ
Copy `.env.example` to `.env` (never commit `.env`) and set:
```
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=us.amazon.nova-lite-v1:0
S3_BUCKET=returniq-evidence-<yourname>
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
```
boto3 reads the two keys from the environment, so export them in the shell that runs uvicorn (or use `aws configure`).

## 5. Verify
`GET http://127.0.0.1:8000/health` should show `"bedrock_configured": true, "s3_configured": true`.
Interpreting a complaint in the UI should show **ai_source: bedrock** instead of the fallback notice.
