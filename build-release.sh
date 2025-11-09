#!/bin/bash

# ========================================
# Release Build Script v1.0.0
# Invoice & Inventory Management System
# ========================================

set -e  # Exit on error

echo ""
echo "========================================"
echo "Building Release v1.0.0"
echo "========================================"
echo ""

# Read version from VERSION file
VERSION=$(cat VERSION)
echo "Version: $VERSION"
echo ""

# Step 1: Stop existing containers
echo "[1/6] Stopping existing containers..."
docker-compose down
echo ""

# Step 2: Build production images
echo "[2/6] Building production Docker images..."
docker-compose -f docker-compose.prod.yml build --no-cache
echo ""

# Step 3: Tag images with version
echo "[3/6] Tagging images with version $VERSION..."
docker tag pdf_convertor_excel-backend:1.0.0 pdf_convertor_excel-backend:$VERSION
docker tag pdf_convertor_excel-frontend:1.0.0 pdf_convertor_excel-frontend:$VERSION
docker tag pdf_convertor_excel-backend:1.0.0 pdf_convertor_excel-backend:latest
docker tag pdf_convertor_excel-frontend:1.0.0 pdf_convertor_excel-frontend:latest
echo ""

# Step 4: Start production containers
echo "[4/6] Starting production containers..."
docker-compose -f docker-compose.prod.yml up -d
echo ""

# Step 5: Wait for services to be ready
echo "[5/6] Waiting for services to start..."
sleep 10
echo ""

# Step 6: Verify deployment
echo "[6/6] Verifying deployment..."
docker ps --filter "name=backend-prod" --filter "name=frontend-prod"
echo ""

# Check health
echo "Checking backend health..."
if curl -s http://localhost:8000/version > /dev/null; then
    echo "✓ Backend: OK"
else
    echo "✗ Backend: FAILED"
fi

if curl -s http://localhost:3000 > /dev/null; then
    echo "✓ Frontend: OK"
else
    echo "✗ Frontend: FAILED"
fi

echo ""
echo "========================================"
echo "Release Build Complete!"
echo "========================================"
echo ""
echo "Application Information:"
echo "  Version: $VERSION"
echo "  Frontend: http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "  SQLite Browser: http://localhost:8080"
echo ""
echo "To view logs:"
echo "  docker logs backend-prod"
echo "  docker logs frontend-prod"
echo ""
echo "========================================"
