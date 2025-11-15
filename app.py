from flask import Flask, request, jsonify, render_template, send_file, redirect, url_for
from werkzeug.utils import secure_filename
import os
import json
import secrets
import string
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import qrcode
from io import BytesIO
import zipfile
from pathlib import Path

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['DATA_FOLDER'] = 'data'

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['DATA_FOLDER'], exist_ok=True)

METADATA_FILE = os.path.join(app.config['DATA_FOLDER'], 'links.json')

def load_metadata():
    """Load metadata from JSON file"""
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_metadata(metadata):
    """Save metadata to JSON file"""
    with open(METADATA_FILE, 'w') as f:
        json.dump(metadata, f, indent=2)

def generate_code(length=8):
    """Generate a random short code"""
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))

def generate_key():
    """Generate encryption key"""
    return Fernet.generate_key()

def derive_key_from_password(password, salt=None):
    """Derive a Fernet key from a password using PBKDF2"""
    if salt is None:
        salt = os.urandom(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key, salt

def encrypt_file(file_path, key):
    """Encrypt a file"""
    fernet = Fernet(key)
    with open(file_path, 'rb') as f:
        data = f.read()
    encrypted_data = fernet.encrypt(data)
    encrypted_path = file_path + '.encrypted'
    with open(encrypted_path, 'wb') as f:
        f.write(encrypted_data)
    return encrypted_path

def decrypt_file(encrypted_path, key):
    """Decrypt a file"""
    fernet = Fernet(key)
    with open(encrypted_path, 'rb') as f:
        encrypted_data = f.read()
    decrypted_data = fernet.decrypt(encrypted_data)
    return decrypted_data

def is_expired(expires_at):
    """Check if link is expired"""
    if expires_at is None:
        return False
    return datetime.fromisoformat(expires_at) < datetime.now()

def cleanup_expired():
    """Remove expired files and metadata"""
    metadata = load_metadata()
    expired_codes = []
    for code, info in metadata.items():
        if is_expired(info.get('expires_at')):
            expired_codes.append(code)
            # Delete file(s)
            if 'files' in info:
                for file_path in info['files']:
                    if os.path.exists(file_path):
                        os.remove(file_path)
            elif 'file_path' in info and os.path.exists(info['file_path']):
                os.remove(info['file_path'])
    
    for code in expired_codes:
        del metadata[code]
    
    if expired_codes:
        save_metadata(metadata)

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    cleanup_expired()
    
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    if not files or files[0].filename == '':
        return jsonify({'error': 'No files selected'}), 400
    
    encrypted = request.form.get('encrypted', 'false').lower() == 'true'
    expiry_hours = int(request.form.get('expiry_hours', 24))
    expiry_time = datetime.now() + timedelta(hours=expiry_hours) if expiry_hours > 0 else None
    password = request.form.get('password', '').strip()
    
    code = generate_code()
    metadata = load_metadata()
    
    uploaded_files = []
    encryption_key = None
    password_protected = False
    salt = None
    
    if encrypted:
        if password:
            # Use password-based encryption
            encryption_key, salt = derive_key_from_password(password)
            password_protected = True
        else:
            # Use auto-generated key
            encryption_key = generate_key()
    
    # Handle single or multiple files
    if len(files) == 1:
        file = files[0]
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{code}_{filename}")
        file.save(file_path)
        
        if encrypted:
            encrypted_path = encrypt_file(file_path, encryption_key)
            os.remove(file_path)  # Remove unencrypted file
            file_path = encrypted_path
        
        metadata[code] = {
            'file_path': file_path,
            'original_filename': filename,
            'created_at': datetime.now().isoformat(),
            'expires_at': expiry_time.isoformat() if expiry_time else None,
            'encrypted': encrypted,
            'size': os.path.getsize(file_path)
        }
        uploaded_files.append(filename)
    else:
        # Multiple files - create a bundle
        bundle_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{code}_bundle.zip")
        with zipfile.ZipFile(bundle_path, 'w') as zipf:
            for file in files:
                filename = secure_filename(file.filename)
                zipf.writestr(filename, file.read())
                uploaded_files.append(filename)
        
        if encrypted:
            encrypted_path = encrypt_file(bundle_path, encryption_key)
            os.remove(bundle_path)
            bundle_path = encrypted_path
        
        metadata[code] = {
            'file_path': bundle_path,
            'original_filenames': uploaded_files,
            'created_at': datetime.now().isoformat(),
            'expires_at': expiry_time.isoformat() if expiry_time else None,
            'encrypted': encrypted,
            'is_bundle': True,
            'size': os.path.getsize(bundle_path)
        }
    
    if encryption_key:
        if password_protected:
            # Store salt for password-based decryption
            metadata[code]['password_protected'] = True
            metadata[code]['salt'] = base64.b64encode(salt).decode()
            # Don't store the key - it will be derived from password on download
        else:
            # Store auto-generated key
            metadata[code]['encryption_key'] = encryption_key.decode()
    
    save_metadata(metadata)
    
    base_url = request.host_url.rstrip('/')
    link = f"{base_url}/s/{code}"
    if encrypted and not password_protected:
        # Only add key to URL if not password-protected
        link += f"?key={encryption_key.decode()}"
    
    return jsonify({
        'code': code,
        'link': link,
        'qr_url': f"{base_url}/qr/{code}",
        'encrypted': encrypted,
        'password_protected': password_protected,
        'expires_at': expiry_time.isoformat() if expiry_time else None,
        'files': uploaded_files
    })

@app.route('/s/<code>')
def short_link(code):
    """Short link redirect to download"""
    metadata = load_metadata()
    
    if code not in metadata:
        return jsonify({'error': 'Link not found'}), 404
    
    info = metadata[code]
    
    if is_expired(info.get('expires_at')):
        return jsonify({'error': 'Link has expired'}), 410
    
    # Preserve query parameters (e.g., encryption key)
    query_string = request.query_string.decode('utf-8')
    if query_string:
        return redirect(url_for('download_file', code=code) + '?' + query_string)
    return redirect(url_for('download_file', code=code))

@app.route('/download/<code>')
def download_file(code):
    """Download file"""
    cleanup_expired()
    metadata = load_metadata()
    
    if code not in metadata:
        return jsonify({'error': 'Link not found'}), 404
    
    info = metadata[code]
    
    if is_expired(info.get('expires_at')):
        return jsonify({'error': 'Link has expired'}), 410
    
    file_path = info['file_path']
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # Handle encrypted files
    if info.get('encrypted'):
        # Check if password-protected
        if info.get('password_protected'):
            password = request.args.get('password')
            if not password:
                # Redirect to password entry page
                return render_template('password.html', code=code)
            
            # Derive key from password
            salt = base64.b64decode(info['salt'].encode())
            key, _ = derive_key_from_password(password, salt)
        else:
            # Use stored key or key from URL
            key_param = request.args.get('key')
            if not key_param:
                # Try to get from metadata if available (for API access)
                if 'encryption_key' in info:
                    key_param = info['encryption_key']
                else:
                    return jsonify({'error': 'Encryption key required. Add ?key=YOUR_KEY to the URL'}), 400
            
            key = key_param.encode() if isinstance(key_param, str) else key_param
        
        try:
            decrypted_data = decrypt_file(file_path, key)
            
            # Determine filename
            if info.get('is_bundle'):
                filename = 'bundle.zip'
            else:
                filename = info.get('original_filename', 'file')
            
            return send_file(
                BytesIO(decrypted_data),
                mimetype='application/octet-stream',
                as_attachment=True,
                download_name=filename
            )
        except Exception as e:
            # Wrong password or decryption failed
            if info.get('password_protected'):
                error_msg = 'Invalid password. Please try again.'
                return redirect(url_for('download_file', code=code) + '?error=' + error_msg)
            return jsonify({'error': 'Decryption failed'}), 400
    
    # Regular file download
    if info.get('is_bundle'):
        filename = 'bundle.zip'
    else:
        filename = info.get('original_filename', 'file')
    
    return send_file(file_path, as_attachment=True, download_name=filename)

@app.route('/qr/<code>')
def generate_qr(code):
    """Generate QR code for link"""
    metadata = load_metadata()
    
    if code not in metadata:
        return jsonify({'error': 'Link not found'}), 404
    
    info = metadata[code]
    base_url = request.host_url.rstrip('/')
    link = f"{base_url}/s/{code}"
    
    # Add key to QR code if not password-protected
    if info.get('encrypted') and not info.get('password_protected') and 'encryption_key' in info:
        link += f"?key={info['encryption_key']}"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(link)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

# API Routes
@app.route('/api/upload', methods=['POST'])
def api_upload():
    """API endpoint for file upload"""
    return upload_file()

@app.route('/api/link/<code>', methods=['GET'])
def api_get_link(code):
    """API endpoint to get link information"""
    cleanup_expired()
    metadata = load_metadata()
    
    if code not in metadata:
        return jsonify({'error': 'Link not found'}), 404
    
    info = metadata[code].copy()
    
    # Remove sensitive data
    if 'encryption_key' in info:
        info['encrypted'] = True
        del info['encryption_key']
    
    if 'file_path' in info:
        del info['file_path']
    
    if is_expired(info.get('expires_at')):
        info['expired'] = True
    
    base_url = request.host_url.rstrip('/')
    info['link'] = f"{base_url}/s/{code}"
    info['qr_url'] = f"{base_url}/qr/{code}"
    
    return jsonify(info)

@app.route('/api/link/<code>', methods=['DELETE'])
def api_delete_link(code):
    """API endpoint to delete a link"""
    metadata = load_metadata()
    
    if code not in metadata:
        return jsonify({'error': 'Link not found'}), 404
    
    info = metadata[code]
    
    # Delete file
    if 'file_path' in info and os.path.exists(info['file_path']):
        os.remove(info['file_path'])
    
    del metadata[code]
    save_metadata(metadata)
    
    return jsonify({'message': 'Link deleted successfully'})

@app.route('/api/qr/<code>', methods=['GET'])
def api_qr(code):
    """API endpoint for QR code"""
    return generate_qr(code)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

