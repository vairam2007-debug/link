// Theme management
const themeToggle = document.getElementById('theme-toggle');
const themeIcon = document.getElementById('theme-icon');
const html = document.documentElement;

// Load saved theme or default to light
const savedTheme = localStorage.getItem('theme') || 'light';
html.setAttribute('data-theme', savedTheme);
updateThemeIcon(savedTheme);

themeToggle.addEventListener('click', () => {
    const currentTheme = html.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
});

function updateThemeIcon(theme) {
    themeIcon.textContent = theme === 'dark' ? '☀️' : '🌙';
}

// File upload handling
const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');
const uploadBtn = document.getElementById('upload-btn');
const fileInfo = document.getElementById('file-info');
const resultSection = document.getElementById('result-section');
const loading = document.getElementById('loading');
const errorMessage = document.getElementById('error-message');
const encryptCheckbox = document.getElementById('encrypt-checkbox');
const passwordGroup = document.getElementById('password-group');
const passwordInput = document.getElementById('password-input');

let selectedFiles = [];

// Show/hide password input when encryption is toggled
encryptCheckbox.addEventListener('change', () => {
    if (encryptCheckbox.checked) {
        passwordGroup.style.display = 'flex';
    } else {
        passwordGroup.style.display = 'none';
        passwordInput.value = '';
    }
});

// Click to browse
uploadArea.addEventListener('click', () => {
    fileInput.click();
});

// File input change
fileInput.addEventListener('change', (e) => {
    handleFiles(e.target.files);
});

// Drag and drop
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    handleFiles(e.dataTransfer.files);
});

function handleFiles(files) {
    selectedFiles = Array.from(files);
    displayFileInfo();
    uploadBtn.disabled = selectedFiles.length === 0;
}

function displayFileInfo() {
    const maxSize = 100 * 1024 * 1024; // 100MB
    let totalSize = 0;
    
    fileInfo.innerHTML = '';
    
    selectedFiles.forEach((file, index) => {
        totalSize += file.size;
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        
        const fileName = document.createElement('span');
        fileName.className = 'file-name';
        fileName.textContent = file.name;
        
        const fileSize = document.createElement('span');
        fileSize.className = 'file-size';
        fileSize.textContent = formatFileSize(file.size);
        
        if (file.size > maxSize) {
            fileSize.style.color = 'var(--error)';
            fileSize.textContent += ' (exceeds limit!)';
        }
        
        fileItem.appendChild(fileName);
        fileItem.appendChild(fileSize);
        fileInfo.appendChild(fileItem);
    });
    
    // Show total size
    if (selectedFiles.length > 1) {
        const totalItem = document.createElement('div');
        totalItem.className = 'file-item';
        totalItem.style.marginTop = '10px';
        totalItem.style.paddingTop = '10px';
        totalItem.style.borderTop = '2px solid var(--border)';
        
        const totalLabel = document.createElement('span');
        totalLabel.className = 'file-name';
        totalLabel.textContent = `Total (${selectedFiles.length} files)`;
        totalLabel.style.fontWeight = 'bold';
        
        const totalSizeSpan = document.createElement('span');
        totalSizeSpan.className = 'file-size';
        totalSizeSpan.textContent = formatFileSize(totalSize);
        totalSizeSpan.style.fontWeight = 'bold';
        
        if (totalSize > maxSize) {
            totalSizeSpan.style.color = 'var(--error)';
        }
        
        totalItem.appendChild(totalLabel);
        totalItem.appendChild(totalSizeSpan);
        fileInfo.appendChild(totalItem);
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Upload functionality
uploadBtn.addEventListener('click', async () => {
    if (selectedFiles.length === 0) return;
    
    const maxSize = 100 * 1024 * 1024; // 100MB
    const totalSize = selectedFiles.reduce((sum, file) => sum + file.size, 0);
    
    if (totalSize > maxSize) {
        showError('Total file size exceeds 100MB limit');
        return;
    }
    
    // Check individual files
    for (const file of selectedFiles) {
        if (file.size > maxSize) {
            showError(`${file.name} exceeds 100MB limit`);
            return;
        }
    }
    
    loading.style.display = 'block';
    resultSection.style.display = 'none';
    errorMessage.style.display = 'none';
    uploadBtn.disabled = true;
    
    try {
        const formData = new FormData();
        selectedFiles.forEach(file => {
            formData.append('files', file);
        });
        
        const isEncrypted = document.getElementById('encrypt-checkbox').checked;
        formData.append('encrypted', isEncrypted);
        formData.append('expiry_hours', document.getElementById('expiry-select').value);
        
        // Add password if provided
        if (isEncrypted && passwordInput.value.trim()) {
            formData.append('password', passwordInput.value);
        }
        
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Upload failed');
        }
        
        const data = await response.json();
        displayResult(data);
        
    } catch (error) {
        showError(error.message);
    } finally {
        loading.style.display = 'none';
        uploadBtn.disabled = false;
    }
});

function displayResult(data) {
    // Show result section
    resultSection.style.display = 'block';
    
    // Set link
    const linkInput = document.getElementById('link-input');
    linkInput.value = data.link;
    
    // Set expiry
    const expiryElement = document.getElementById('link-expiry');
    if (data.expires_at) {
        const expiryDate = new Date(data.expires_at);
        expiryElement.textContent = expiryDate.toLocaleString();
    } else {
        expiryElement.textContent = 'Never';
    }
    
    // Set files
    const filesElement = document.getElementById('link-files');
    if (data.files && data.files.length > 0) {
        filesElement.textContent = data.files.join(', ');
    } else {
        filesElement.textContent = '1 file';
    }
    
    // Set status
    const statusElement = document.getElementById('link-status');
    if (data.encrypted) {
        if (data.password_protected) {
            statusElement.textContent = 'Password Protected';
            statusElement.style.color = 'var(--accent)';
        } else {
            statusElement.textContent = 'Encrypted';
            statusElement.style.color = 'var(--accent)';
        }
    } else {
        statusElement.textContent = 'Active';
        statusElement.style.color = 'var(--success)';
    }
    
    // Generate QR code
    generateQRCode(data.link);
    
    // Scroll to result
    resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function generateQRCode(text) {
    const qrContainer = document.getElementById('qr-container');
    qrContainer.innerHTML = '';
    
    QRCode.toCanvas(qrContainer, text, {
        width: 400,
        margin: 3,
        color: {
            dark: '#000000',
            light: '#FFFFFF'
        }
    }, (error) => {
        if (error) {
            console.error('QR code generation error:', error);
            qrContainer.innerHTML = '<p>Failed to generate QR code</p>';
        } else {
            // Make QR code more visible
            qrContainer.style.display = 'flex';
        }
    });
}

// Copy link functionality
const copyBtn = document.getElementById('copy-btn');
copyBtn.addEventListener('click', () => {
    const linkInput = document.getElementById('link-input');
    linkInput.select();
    document.execCommand('copy');
    
    const originalText = copyBtn.textContent;
    copyBtn.textContent = 'Copied!';
    copyBtn.classList.add('copied');
    
    setTimeout(() => {
        copyBtn.textContent = originalText;
        copyBtn.classList.remove('copied');
    }, 2000);
});


// New upload button
const newUploadBtn = document.getElementById('new-upload-btn');
newUploadBtn.addEventListener('click', () => {
    resultSection.style.display = 'none';
    selectedFiles = [];
    fileInput.value = '';
    fileInfo.innerHTML = '';
    uploadBtn.disabled = true;
    document.getElementById('encrypt-checkbox').checked = false;
    document.getElementById('expiry-select').value = '24';
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
});

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
    setTimeout(() => {
        errorMessage.style.display = 'none';
    }, 5000);
}

