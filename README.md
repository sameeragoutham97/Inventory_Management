# Invoice & Inventory Management System

**Version:** 1.0.0
**Release Date:** January 10, 2025

A comprehensive web solution to convert the invoice into Excel template so you can create a PO orders

## Features

### Invoice Management
- 📄 Upload PDF invoices with automatic data extraction
- 📊 View all invoices with pagination and search
- 🔍 Detailed invoice view with line items
- 🗑️ Delete invoices with ownership verification

### Inventory Management
- 📦 Upload Excel inventory files (30,000+ rows supported)
- ⚡ Bulk import with progress tracking
- 🔄 Smart duplicate detection and updates
- 🔎 Search and filter inventory

### Purchase Order Export
- 📤 Generate Excel purchase orders from template
- 🎯 Match invoice SKUs with inventory
- ✅ Multi-invoice selection
- 📈 Matched/unmatched item statistics

### User Management
- 🔐 Secure authentication with JWT tokens
- 👤 User registration and profile management
- 🔒 Password hashing with bcrypt
- 🏢 Multi-tenant data isolation

## Quick Start

### Prerequisites
- Docker Desktop installed
- Git installed
- 8GB RAM minimum
- Ports 3000, 8000, 8080 available

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/sameeragoutham97/PDF_convertor_Excel.git
   cd PDF_convertor_Excel
   ```

2. **Build and run release version**

   **Windows:**
   ```batch
   build-release.bat
   ```

   **Unix/Linux/Mac:**
   ```bash
   chmod +x build-release.sh
   ./build-release.sh
   ```

3. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - SQLite Browser: http://localhost:8080

### Default Credentials
```
Email: user@example.com
Password: Secure11
```

**⚠️ Important:** Change default credentials in production!

## Usage Guide

### 1. Upload Inventory
1. Log in to the dashboard
2. Click "Upload Inventory" tab
3. Select your Excel file (.xlsx or .xls)
   - Headers must be in **Row 10**
   - Data starts from **Row 11**
4. View results in "My Inventory" tab

### 2. Upload Invoices
1. Click "Upload Invoice" tab
2. Select PDF invoice files
3. Click "Process Files"
4. View uploaded invoices in "My Invoices" tab

### 3. Export Purchase Orders
1. Click "Export" tab
2. Select supplier from dropdown
3. Check invoices to include
4. Click "Export to Excel"

## Technical Stack

**Backend:** FastAPI (Python 3.11) • SQLAlchemy • SQLite • JWT Authentication
**Frontend:** React 18.2 • Tailwind CSS • Axios
**Deployment:** Docker • Docker Compose

## API Documentation

Interactive API documentation: http://localhost:8000/docs

## Version

Current Version: **1.0.0**

```bash
curl http://localhost:8000/version
```

## Support

GitHub Issues: https://github.com/sameeragoutham97/PDF_convertor_Excel/issues

---

**Built with ❤️ by Sameera Goutham**
