import json
import os
import logging
import boto3

from decimal import Decimal, InvalidOperation
from botocore.exceptions import ClientError

# Application configuration
TABLE_NAME = os.environ["TABLE_NAME"]

# Configure application logging
logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

# Initialize DynamoDB connection
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)

def serialize_data(data):
    if isinstance(data, list):
        return [serialize_data(item) for item in data]

    if isinstance(data, dict):
        result = {}

        for key, value in data.items():
            if key == "price":
                result[key] = format(Decimal(str(value)), ".2f")
            elif key == "stock_quantity":
                result[key] = int(value)
            else:
                result[key] = serialize_data(value)

        return result

    return data


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(serialize_data(body))
    }


def validate_product(data):
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")

    required_fields = [
        "product_id",
        "product_name",
        "category",
        "price",
        "stock_quantity"
    ]

    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")

    # Validate text fields
    text_limits = {
        "product_id": 50,
        "product_name": 100,
        "category": 50
    }

    for field, limit in text_limits.items():
        value = data[field]

        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string")

        if not value.strip() or len(value.strip()) > limit:
            raise ValueError(f"Invalid length for {field}")

    # Validate product price
    try:
        price = Decimal(str(data["price"]))
    except (InvalidOperation, ValueError):
        raise ValueError("Price must be a valid number")

    if not price.is_finite() or price <= 0:
        raise ValueError("Price must be greater than zero")

    if price.as_tuple().exponent < -2 or price > Decimal("999999.99"):
        raise ValueError("Price exceeds supported precision or range")

    # Validate inventory quantity
    quantity = data["stock_quantity"]

    if type(quantity) is not int or quantity < 0 or quantity > 1000000000:
        raise ValueError("Stock quantity must be a non-negative integer up to 1000000000")

    return {
        "product_id": data["product_id"].strip(),
        "product_name": data["product_name"].strip(),
        "category": data["category"].strip(),
        "price": price,
        "stock_quantity": quantity
    } 


def create_product(data):
    product = validate_product(data)

    table.put_item(
        Item=product,
        ConditionExpression="attribute_not_exists(product_id)"
    )

    return response(201, {
        "message": "Product created",
        "product": product
    })


def get_product(product_id):
    result = table.get_item(
        Key={"product_id": product_id}
    )

    product = result.get("Item")

    if not product:
        return response(404, {"error": "Product not found"})

    return response(200, product)


def list_products():
    result = table.scan(Limit=100)

    return response(200, {
        "count": result["Count"],
        "products": result["Items"],
        "has_more": "LastEvaluatedKey" in result
    })


def update_product(product_id, data):
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")

    product = validate_product({
        **data,
        "product_id": product_id
    })

    table.put_item(
        Item=product,
        ConditionExpression="attribute_exists(product_id)"
    )

    return response(200, {
        "message": "Product updated",
        "product": product
    })


def delete_product(product_id):
    table.delete_item(
        Key={"product_id": product_id},
        ConditionExpression="attribute_exists(product_id)"
    )

    return response(200, {
        "message": "Product deleted",
        "product_id": product_id
    })


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("rawPath", "")
    product_id = (event.get("pathParameters") or {}).get("id")

    logger.info(
        "Request received: method=%s path=%s",
        method,
        path
    )

    try:
        if method == "GET" and path == "/products":
            return list_products()

        if method == "GET" and product_id:
            return get_product(product_id)

        if method == "POST" and path == "/products":
            data = json.loads(event.get("body") or "{}")
            return create_product(data)

        if method == "PUT" and product_id:
            data = json.loads(event.get("body") or "{}")
            return update_product(product_id, data)

        if method == "DELETE" and product_id:
            return delete_product(product_id)

        return response(404, {"error": "Route not found"})

    except json.JSONDecodeError:
        return response(400, {"error": "Invalid JSON body"})

    except ValueError as error:
        logger.warning("Validation failed")
        return response(400, {"error": str(error)})

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code == "ConditionalCheckFailedException":
            if method == "POST":
                return response(409, {
                    "error": "Product already exists"
                })

            return response(404, {
                "error": "Product not found"
            })

        logger.exception("DynamoDB operation failed")
        return response(500, {
            "error": "Internal server error"
        })

    except Exception:
        logger.exception("Unexpected application error")
        return response(500, {
            "error": "Internal server error"
        })
