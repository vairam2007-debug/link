# File to QR+Link Web Application

A modern web application for converting files to shareable links with QR codes. Features include encryption, auto-expiry, multiple file support, URL shortening, and API access.

## Features

- **File to Link + QR**: Upload files and get instant shareable links with QR codes
- **Auto-Expiry**: Set expiration times (1 hour, 24 hours, 7 days, 30 days, or never)
- **Encryption**: Encrypt files with AES-256 before storage
- **Multiple Files**: Upload multiple files that are bundled into a single link
- **URL Shortener**: Generate short, memorable links for easy sharing
- **Dark/Light Mode**: Toggle between themes with persistent preference
- **File Size Indicator**: Visual feedback on file sizes and limits
- **Drag & Drop**: Intuitive file upload interface
- **API Access**: RESTful API for programmatic access

## Installation

1. **Clone or download this repository**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Open your browser** and navigate to:
   ```
   http://localhost:5000
   ```

## Usage

### Web Interface

1. **Upload Files**:
   - Drag and drop files onto the upload area, or click to browse
   - Select encryption option if needed
   - Choose expiry time
   - Click "Upload Files"

2. **Share Your Link**:
   - Copy the generated link
   - Download or share the QR code
   - Link expires automatically based on your settings

### API Endpoints

#### Upload File(s)
```bash
POST /api/upload
Content-Type: multipart/form-data

Parameters:
- files: File(s) to upload
- encrypted: true/false (optional, default: false)
- expiry_hours: Number (optional, default: 24)

Response:
{
  "code": "abc12345",
  "link": "http://localhost:5000/s/abc12345",
  "qr_url": "http://localhost:5000/qr/abc12345",
  "encrypted": false,
  "expires_at": "2024-01-02T12:00:00",
  "files": ["example.pdf"]
}
```

#### Get Link Information
```bash
GET /api/link/<code>

Response:
{
  "original_filename": "example.pdf",
  "created_at": "2024-01-01T12:00:00",
  "expires_at": "2024-01-02T12:00:00",
  "encrypted": false,
  "size": 1024000,
  "link": "http://localhost:5000/s/abc12345",
  "qr_url": "http://localhost:5000/qr/abc12345"
}
```

#### Delete Link
```bash
DELETE /api/link/<code>

Response:
{
  "message": "Link deleted successfully"
}
```

#### Get QR Code
```bash
GET /api/qr/<code>

Returns: PNG image of QR code
```

## Configuration

Edit `config.py` to customize:
- Maximum file size (default: 100MB)
- Default expiry time
- Code length
- Upload and data directories

## Security Notes

- **Encryption**: Encrypted files use AES-256 encryption. The decryption key is included in the URL fragment (after `#`), which is not sent to the server.
- **File Storage**: Files are stored locally in the `uploads/` directory. Ensure proper file permissions.
- **Production**: Change the `SECRET_KEY` in production. Consider using environment variables.

## File Structure

```
l1/
├── app.py                 # Flask application
├── config.py             # Configuration settings
├── requirements.txt      # Python dependencies
├── templates/
│   └── index.html       # Main UI
├── static/
│   ├── css/
│   │   └── style.css    # Styling
│   └── js/
│       └── script.js    # Frontend logic
├── uploads/             # Stored files (created automatically)
└── data/                # Metadata storage (created automatically)
```

## Limitations

- Maximum file size: 100MB (configurable)
- Files are stored locally (not suitable for large-scale deployments)
- No user authentication (all links are public)
- Expired files are cleaned up on access (not automatically in background)

## License

This project is open source and available for personal and commercial use.

