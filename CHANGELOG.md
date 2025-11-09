# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-01-10

### Added

#### Invoice Management
- PDF invoice upload and parsing with automatic data extraction
- Invoice storage in SQLite database with user isolation
- Invoice listing with pagination (100 items per page)
- Invoice detail view with all line items
- Invoice deletion functionality with ownership verification
- Support for multiple invoice formats with flexible SKU extraction

#### Inventory Management
- Excel inventory file upload (.xlsx/.xls)
- Bulk import optimization for large files (30,000+ rows)
- Real-time upload progress indicator
- Inventory parsing from Row 10 headers, data starting Row 11
- Support for 8 inventory columns:
  - ProductId
  - ManufacturerSKU
  - SupplierSKU
  - ShortDescription
  - BuyPriceEx
  - POSPrice
  - ProductType
  - SupplierCode
- Duplicate detection and smart update (by ProductId + SupplierCode)
- Inventory listing with search and pagination
- Row number tracking for traceability

#### Export Functionality
- Purchase order Excel generation from template
- Supplier code dropdown (auto-populated from inventory)
- Multi-invoice selection with checkboxes
- SKU matching between invoices and inventory
- Automatic Excel file generation with:
  - Product Master sheet population
  - Supplier-specific sheet creation
  - Quantity mapping from invoices
  - SupplierSKU2 field population
- Matched/unmatched item statistics
- Template preservation (headers, formatting, formulas)

#### User Authentication
- JWT-based authentication system
- User registration with email and password
- Secure login with bcrypt password hashing
- Token refresh mechanism
- User profile management
- Account status tracking (active, verified)

#### Dashboard & UI
- Modern responsive UI with Tailwind CSS
- Tabbed dashboard interface:
  - Upload Invoice
  - My Invoices
  - Upload Inventory
  - My Inventory
  - Export
  - Profile
- Real-time upload progress indicators
- Success/error feedback messages
- Search functionality across all data
- Pagination for large datasets

#### API & Backend
- FastAPI REST API with automatic documentation
- SQLAlchemy ORM with SQLite database
- Comprehensive logging for debugging
- Version endpoint (/version) for deployment tracking
- CORS support for frontend integration
- File upload validation and error handling

#### Development & Deployment
- Docker Compose multi-container setup
- Development and production configurations
- Hot-reload for backend and frontend
- SQLite Web browser for database inspection
- Automated build scripts (Windows & Unix)
- Version management system

### Technical Details

#### Backend Stack
- Python 3.11
- FastAPI
- SQLAlchemy 2.0.32
- Pandas for Excel processing
- OpenPyXL for Excel generation
- PyPDF2 for PDF parsing
- JWT authentication with OAuth2

#### Frontend Stack
- React 18.2.0
- Tailwind CSS
- Axios for API calls
- React Router for navigation
- Material-UI components

#### Database
- SQLite with optimized indexes
- User data isolation
- Composite unique constraints
- Automatic timestamps (created_at, updated_at)

#### Performance Optimizations
- Bulk insert for inventory (50-70% faster)
- Efficient duplicate detection
- Optimized database queries with indexes
- Progress tracking for large uploads

### Security
- Password hashing with bcrypt
- JWT token-based authentication
- User data isolation (multi-tenant)
- Authorization checks on all protected endpoints
- File type validation
- SQL injection prevention via ORM

### Known Limitations
- Excel templates must have specific header structure
- Invoice SKU matching requires exact SupplierSKU match
- SQLite database (not recommended for high concurrency)
- No batch export for multiple suppliers

### Documentation
- API documentation available at /docs
- Inline code documentation
- Docker deployment guides
- VERSION file for release tracking

---

## Release Information

**Version:** 1.0.0
**Release Date:** 2025-01-10
**Build Type:** Production Release

### Deployment

To deploy this release:

```bash
# Windows
build-release.bat

# Unix/Linux/Mac
chmod +x build-release.sh
./build-release.sh
```

### Ports
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- SQLite Browser: http://localhost:8080

### Default Credentials
- Email: user@example.com
- Password: Secure11

**Note:** Change default credentials in production environments.
