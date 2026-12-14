# SELVA | Serverless Inventory Management API

![AWS](https://img.shields.io/badge/AWS-Cloud-FF9900)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![Architecture](https://img.shields.io/badge/Architecture-Serverless-green)
![Security](https://img.shields.io/badge/Security-IAM-blue)
![Database](https://img.shields.io/badge/Database-DynamoDB-4053D6)

## Project Overview

SELVA is a premium performance running apparel brand that I am developing alongside my cloud engineering portfolio.

For this project, I designed and implemented a serverless inventory management API that allows authorized users to create, retrieve, update and delete product records without maintaining dedicated application servers.

My objective was to build a backend that could support an early-stage business with unpredictable demand while minimizing infrastructure management and unnecessary operating costs.

This project builds on my previous SELVA cloud implementations, shifting the focus from website hosting and scalable infrastructure to backend application development, API security and managed databases.

## Business Requirements

- Maintain product information and available inventory.
- Support authenticated inventory management operations.
- Prevent duplicate product records.
- Reject invalid product information.
- Persist inventory independently of application execution.
- Monitor application activity and troubleshoot failures.
- Avoid maintaining continuously running application servers.

## Architecture

```mermaid
flowchart LR
    Client["Authorized API Client"]
    Gateway["Amazon API Gateway<br/>HTTP API"]
    Lambda["AWS Lambda<br/>Python 3.13"]
    DB[("Amazon DynamoDB<br/>SELVA-Inventory")]
    IAM["IAM Execution Role"]
    Logs["Amazon CloudWatch Logs"]

    Client -->|"HTTPS / SigV4"| Gateway
    Gateway -->|"Lambda Integration"| Lambda
    Lambda -->|"CRUD Operations"| DB
    IAM -.->|"Resource Permissions"| Lambda
    Lambda -->|"Application Logs"| Logs
```

### Request Flow

1. An authorized client sends an HTTPS request signed using AWS Signature Version 4.
2. API Gateway validates the request's IAM authorization and matches the appropriate route.
3. API Gateway invokes the Lambda function.
4. Lambda processes the request and validates the supplied data.
5. Lambda performs the required DynamoDB operation using its execution role.
6. The application returns a structured JSON response.
7. Application logs and Lambda execution reports are recorded in CloudWatch.

## AWS Services

| Service | Responsibility |
|---|---|
| Amazon API Gateway | HTTPS endpoints, request routing and IAM authorization |
| AWS Lambda | Application logic, validation and database operations |
| Amazon DynamoDB | Persistent product inventory storage |
| AWS IAM | Authentication, authorization and resource permissions |
| Amazon CloudWatch | Application logging and execution monitoring |
| AWS CloudShell | Authenticated API testing |

## Architectural Decisions

### Serverless Compute

I selected Lambda instead of EC2 because inventory management requests are intermittent and do not require a continuously running application server.

This reduces server administration and allows compute resources to be allocated when requests are processed.

The trade-off is that Lambda introduces execution limits and potential cold-start latency.

### DynamoDB

I selected DynamoDB because the application primarily retrieves and modifies individual products using a unique product identifier.

The access patterns are straightforward and do not currently require relational joins or complex SQL queries.

The table uses on-demand capacity because the application does not have an established traffic pattern.

For more complex reporting, transactional relationships or order management, a relational database may become more appropriate.

### HTTP API

I selected API Gateway HTTP API to provide a managed HTTPS interface without introducing unnecessary infrastructure.

The application requires straightforward request routing, Lambda integration and IAM authorization.

### IAM Authorization

Inventory management is an administrative operation rather than a public-facing customer feature.

I configured IAM authorization on all five API routes so that unsigned requests cannot directly access inventory operations.

For a future employee-facing application, I would evaluate Amazon Cognito or another identity provider to support individual user identities and role-based access.

## Infrastructure Configuration

| Component | Configuration |
|---|---|
| AWS Region | us-east-2 (Ohio) |
| Lambda function | SELVA-Inventory-API |
| Runtime | Python 3.13 |
| Architecture | x86_64 |
| Lambda memory | 128 MB |
| Lambda timeout | 10 seconds |
| DynamoDB table | SELVA-Inventory |
| Partition key | product_id (String) |
| Capacity mode | On-demand |
| Database encryption | AWS-owned encryption key |
| API type | HTTP API |
| API stage | $default |
| API authorization | AWS IAM |
| Deployment | Manual stage deployment |

## API Endpoints

| Method | Endpoint | Operation | Success Status |
|---|---|---|---|
| POST | /products | Create product | 201 |
| GET | /products | List inventory | 200 |
| GET | /products/{id} | Retrieve product | 200 |
| PUT | /products/{id} | Replace product | 200 |
| DELETE | /products/{id} | Delete product | 200 |

All five routes require IAM authorization.

## Inventory Data Model

Each product contains the following attributes:

| Attribute | Type | Purpose |
|---|---|---|
| product_id | String | Unique product identifier |
| product_name | String | Product display name |
| category | String | Product classification |
| price | Number | Product retail price |
| stock_quantity | Number | Available inventory quantity |

Example API response:

```json
{
    "product_id": "SELVA-001",
    "product_name": "SELVA Half Tights",
    "category": "Running",
    "price": "85.00",
    "stock_quantity": 75
}
```

Prices are serialized as strings with two decimal places to maintain consistent monetary formatting. Inventory quantities are returned as integers.

## Security Implementation

### Lambda Execution Role

The Lambda function uses a dedicated execution role rather than hardcoded AWS credentials.

The custom DynamoDB policy grants only the following operations:

- dynamodb:GetItem
- dynamodb:PutItem
- dynamodb:DeleteItem
- dynamodb:Scan

These permissions are restricted to the SELVA-Inventory table.

CloudWatch logging permissions are provided separately through the AWSLambdaBasicExecutionRole managed policy.

A sanitized version of the custom database policy is available in [iam-policy.json](iam-policy.json).

### API Authentication

I tested authenticated API requests using AWS CloudShell and Signature Version 4.

Unsigned requests were rejected with HTTP 403.

The testing session used an existing AWS role. A production implementation should introduce a dedicated API client role with narrowly scoped execute-api permissions.

### Input Validation

The application validates:

- Required product attributes.
- String types and supported lengths.
- Positive product prices.
- Supported monetary precision.
- Non-negative integer inventory quantities.
- Valid JSON request bodies.

### Conditional Database Operations

DynamoDB conditional expressions prevent duplicate product creation and prevent updates or deletions of nonexistent products.

This avoids relying exclusively on a separate database read before performing a write.

## Error Handling

| Scenario | HTTP Status |
|---|---|
| Invalid request body | 400 |
| Invalid product information | 400 |
| Unauthorized request | 403 |
| Product not found | 404 |
| Duplicate product | 409 |
| Unexpected application failure | 500 |

Unexpected internal errors are logged without exposing detailed infrastructure exceptions to API clients.

## Testing and Validation

I tested the Lambda function directly before integrating it with API Gateway. After validating the application logic, I performed authenticated HTTPS requests through the deployed API.

### Lambda Functional Testing

| Test | Result |
|---|---|
| Create product | Passed |
| Retrieve product | Passed |
| List products | Passed |
| Update product | Passed |
| Reject duplicate product | Passed |
| Reject invalid inventory | Passed |
| Handle missing product | Passed |
| Delete product | Passed |

### End-to-End API Testing

| Scenario | Observed Status | Result |
|---|---|---|
| Create product | 201 | Passed |
| Retrieve individual product | 200 | Passed |
| List inventory | 200 | Passed |
| Update inventory | 200 | Passed |
| Reject duplicate product | 409 | Passed |
| Reject invalid inventory | 400 | Passed |
| Retrieve nonexistent product | 404 | Passed |
| Delete temporary product | 200 | Passed |
| Retrieve deleted product | 404 | Passed |
| Reject unsigned request | 403 | Passed |

Representative Lambda test payloads are available in the [test-events](test-events/) directory.

The repository also includes a reusable [API integration testing script](scripts/test-api.sh), consolidated from the manual testing process.

The individual API operations were tested manually. The consolidated Bash script was added afterward and has not yet been independently executed as a complete test suite.

## Database Verification

After completing the API tests, I independently inspected the DynamoDB table to confirm that the inventory records had persisted correctly.

The following fictional product records were verified:

| Product | Price | Stock | Retail Value |
|---|---:|---:|---:|
| SELVA Half Tights | $85.00 | 75 | $6,375 |
| SELVA 5-Inch Running Shorts | $75.00 | 150 | $11,250 |
| SELVA Performance Singlet | $55.00 | 80 | $4,400 |
| Total | | 305 | $22,025 |

The half tights inventory was successfully updated from 100 to 75 units.

### DynamoDB Scan Results

| Metric | Observed Result |
|---|---:|
| Items returned | 3 |
| Items scanned | 3 |
| Scan efficiency | 100% |
| Read capacity units consumed | 2 |

These results reflect a small development dataset and do not establish database performance at production scale.

## Monitoring and Performance

I used CloudWatch to inspect Lambda invocation reports, execution duration, memory consumption and application errors.

### Observed Lambda Execution Metrics

| Metric | Result |
|---|---:|
| Recent invocations analyzed | 9 |
| Minimum execution duration | 6.48 ms |
| Maximum execution duration | 222.13 ms |
| Median execution duration | 32.04 ms |
| Invocations below 100 ms | 8 of 9 |
| Allocated memory | 128 MB |
| Maximum observed memory usage | 91 MB |
| Peak observed memory utilization | 71.1% |
| Observed cold-start initialization | 514.36 ms |

The function operated within its configured memory allocation during the observed tests.

These measurements represent Lambda execution duration rather than complete client-to-API response latency.

The sample size is limited and should not be interpreted as a production performance benchmark.

## Troubleshooting

### Python Indentation Error

During initial Lambda testing, the function returned a Runtime.UserCodeSyntaxError caused by inconsistent indentation in the Python source.

I inspected the error message, corrected the affected function definition, redeployed the code and successfully repeated the product creation test.

### DynamoDB Response Serialization

Initial responses returned some numeric values as strings with inconsistent formatting because DynamoDB represents numbers using Python Decimal objects.

I introduced explicit response serialization to return monetary values consistently with two decimal places and stock quantities as integers.

### Execution Role Configuration

During configuration, I identified that the function was using a different execution role than the dedicated inventory role.

I updated the function configuration to use the intended role and continued testing the database operations.

### Application Errors vs. Infrastructure Errors

A handled HTTP 400, 404 or 409 response does not necessarily register as a Lambda execution failure.

This highlighted the importance of monitoring application-level behavior in addition to infrastructure metrics.

## Implementation Evidence

### DynamoDB Provisioning

![DynamoDB Table](screenshots/01-dynamodb-table-active.png)

### Least-Privilege Database Policy

![IAM Policy](screenshots/02-iam-least-privilege-policy.png)

### Lambda Implementation

![Lambda Function](screenshots/03-lambda-function.png)

### Successful Lambda Test

![Lambda Test](screenshots/04-lambda-successful-test.png)

### API Gateway Routes

![API Routes](screenshots/05-api-gateway-routes.png)

### API Authorization

![IAM Authorization](screenshots/06-api-authorization.png)

### Successful API Requests

![API Requests](screenshots/07-api-successful-requests.png)

### Error Handling and Security Testing

![Error Handling](screenshots/08-api-error-handling.png)

### Verified Inventory Records

![Inventory Records](screenshots/09-dynamodb-inventory-data.png)

### CloudWatch Monitoring

![CloudWatch](screenshots/10-cloudwatch-monitoring.png)

## Repository Structure

```text
aws-serverless-selva-inventory/
├── README.md
├── lambda_function.py
├── iam-policy.json
├── test-events/
│   ├── create-product.json
│   ├── list-products.json
│   └── invalid-product.json
├── scripts/
│   └── test-api.sh
└── screenshots/
```

## Reproducing the Project

1. Create a DynamoDB table with product_id as its string partition key.
2. Create a dedicated Lambda execution role.
3. Attach the custom DynamoDB policy after replacing the AWS account ID placeholder.
4. Attach the required CloudWatch logging permissions.
5. Create a Python Lambda function and deploy lambda_function.py.
6. Configure the TABLE_NAME and LOG_LEVEL environment variables.
7. Create an API Gateway HTTP API with the five documented routes.
8. Integrate each route with the Lambda function using payload format 2.0.
9. Configure IAM authorization and deploy the API stage.
10. Validate the application using the provided test events and authenticated API requests.

To use the integration testing script from an authenticated AWS environment:

```bash
export API_URL="https://YOUR_API_ID.execute-api.us-east-2.amazonaws.com"
export AWS_REGION="us-east-2"

bash scripts/test-api.sh
```

The script requires AWS CLI v2, a version of curl supporting SigV4 and an AWS identity authorized to invoke the API.

Run integration tests against a development environment rather than production inventory.

## Cost Considerations

The architecture avoids dedicated application servers and provisioned database capacity.

Primary cost drivers include:

- API Gateway requests.
- Lambda invocations and execution duration.
- DynamoDB read and write requests.
- DynamoDB storage.
- CloudWatch log ingestion and retention.
- Applicable data transfer charges.

The development environment uses low-volume, request-based resources. Actual costs depend on usage and applicable AWS pricing.

No production cost benchmark was performed.

## Current Limitations

- Inventory listing uses a bounded DynamoDB Scan without complete pagination support.
- Database reads use default eventual consistency.
- Product updates replace the complete record rather than performing atomic inventory adjustments.
- The application has not undergone load or concurrency testing.
- DynamoDB point-in-time recovery was not enabled.
- Dedicated API Gateway access logging and production alarms were not configured.
- The API uses IAM authorization rather than an employee-facing identity system.
- Infrastructure was provisioned manually.
- The automated integration script requires additional execution and validation.

## Future Improvements

- Provision infrastructure using Terraform.
- Implement complete pagination for inventory retrieval.
- Add atomic stock adjustments and concurrency controls.
- Introduce role-based access for inventory administrators.
- Configure API Gateway access logging and CloudWatch alarms.
- Enable DynamoDB point-in-time recovery.
- Introduce automated testing and CI/CD.
- Perform load testing and Lambda memory optimization.
- Evaluate API throttling and operational cost controls.

## Key Takeaways

This project gave me practical experience designing and implementing a complete serverless backend on AWS.

Beyond connecting AWS services, I worked through application validation, database access patterns, IAM permissions, authenticated API requests, response formatting and operational troubleshooting.

One of the most important lessons was understanding that a working application is only part of a cloud solution. Security, observability, failure handling, maintainability and cost must also influence architectural decisions.

## Author

Abel Jaimes

Computer Science graduate with a minor in Business Administration.

AWS Cloud Portfolio — Project 04
