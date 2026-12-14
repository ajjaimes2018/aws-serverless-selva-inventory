#!/usr/bin/env bash

set -euo pipefail

# SELVA Inventory API - End-to-End Integration Tests
# Requirements: AWS CLI v2, curl with SigV4 support,
# and an authenticated AWS session with API invoke permissions.

: "${API_URL:?Set API_URL before running this script}"

AWS_REGION="${AWS_REGION:-us-east-2}"
API_URL="${API_URL%/}"

# Retrieve temporary AWS credentials
eval "$(aws configure export-credentials --format env)"

# Generate a unique product ID for this test
TEST_ID="SELVA-TEST-$(date +%s)-$$"

PASSED=0
FAILED=0

# Send an authenticated API request and verify its status
test_request() {
    local name="$1"
    local expected="$2"
    shift 2

    local result
    local status

    result=$(curl -sS \
        --aws-sigv4 "aws:amz:${AWS_REGION}:execute-api" \
        --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" \
        -H "x-amz-security-token: ${AWS_SESSION_TOKEN:-}" \
        -H "Content-Type: application/json" \
        -w '\n%{http_code}' \
        "$@")

    status="${result##*$'\n'}"

    echo ""
    echo "TEST: $name"
    echo "${result%$'\n'*}"
    echo "Expected: $expected | Actual: $status"

    if [[ "$status" == "$expected" ]]; then
        echo "PASS"
        PASSED=$((PASSED + 1))
    else
        echo "FAIL"
        FAILED=$((FAILED + 1))
    fi
}

PRODUCT="{\"product_id\":\"$TEST_ID\",\"product_name\":\"SELVA Test Product\",\"category\":\"Running\",\"price\":50.00,\"stock_quantity\":10}"

UPDATED_PRODUCT="{\"product_name\":\"SELVA Test Product\",\"category\":\"Running\",\"price\":50.00,\"stock_quantity\":5}"

INVALID_PRODUCT="{\"product_id\":\"$TEST_ID\",\"product_name\":\"SELVA Test Product\",\"category\":\"Running\",\"price\":50.00,\"stock_quantity\":-10}"

echo "Starting SELVA Inventory API tests"

# Test 1: Create product
test_request "Create product" 201 \
    -X POST "$API_URL/products" \
    -d "$PRODUCT"

# Test 2: Retrieve individual product
test_request "Retrieve product" 200 \
    "$API_URL/products/$TEST_ID"

# Test 3: List inventory
test_request "List inventory" 200 \
    "$API_URL/products"

# Test 4: Update product
test_request "Update product" 200 \
    -X PUT "$API_URL/products/$TEST_ID" \
    -d "$UPDATED_PRODUCT"

# Test 5: Reject duplicate product
test_request "Reject duplicate product" 409 \
    -X POST "$API_URL/products" \
    -d "$PRODUCT"

# Test 6: Reject invalid stock quantity
test_request "Reject invalid inventory" 400 \
    -X POST "$API_URL/products" \
    -d "$INVALID_PRODUCT"

# Test 7: Delete product
test_request "Delete product" 200 \
    -X DELETE "$API_URL/products/$TEST_ID"

# Test 8: Verify deleted product is missing
test_request "Verify product deletion" 404 \
    "$API_URL/products/$TEST_ID"

# Test 9: Reject unsigned requests
STATUS=$(curl -sS -o /dev/null \
    -w '%{http_code}' "$API_URL/products")

echo ""
echo "TEST: Reject unauthorized request"
echo "Expected: 403 | Actual: $STATUS"

if [[ "$STATUS" == "403" ]]; then
    echo "PASS"
    PASSED=$((PASSED + 1))
else
    echo "FAIL"
    FAILED=$((FAILED + 1))
fi

# Display final results
echo ""
echo "=============================="
echo "SELVA API TEST RESULTS"
echo "Passed: $PASSED"
echo "Failed: $FAILED"
echo "Total: $((PASSED + FAILED))"
echo "=============================="

if [[ "$FAILED" -gt 0 ]]; then
    exit 1
fi
