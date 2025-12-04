# Email Cleanup Tool

Professional email management and cleanup automation tool supporting Gmail and Outlook. Analyze mailbox usage, identify cleanup opportunities, and automate email organization with safe backup and dry-run capabilities.

## 🎯 Features

### Email Analysis
- **Storage Analysis** - Breakdown by size, date, and sender
- **Sender Analytics** - Identify top senders and promotional emails
- **Attachment Analysis** - Find large attachments and file types
- **Duplicate Detection** - Locate duplicate emails for cleanup
- **Cleanup Recommendations** - Actionable suggestions with size estimates

### Multi-Provider Support
- **Gmail** - Full Gmail API integration with OAuth2
- **Outlook** - Microsoft Graph API support (coming soon)
- **IMAP** - Universal email server support (coming soon)
- **Unified Interface** - Same commands work across all providers

### Safe Cleanup Operations
- **Dry-Run Mode** - Preview changes before execution
- **Automatic Backups** - JSON exports before deletion
- **Batch Processing** - Efficient handling of large mailboxes
- **Progress Tracking** - Real-time status updates
- **Selective Cleanup** - Target specific criteria

## 🚀 Quick Start

### Installation
```bash
# Clone repository
git clone https://github.com/julianmolinagoni/email-cleanup-tool.git
cd email-cleanup-tool

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp config/.env.example .env
# Edit .env with your API credentials
```

### Gmail Setup
1. **Create Google Cloud Project**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create new project or select existing
   - Enable Gmail API

2. **Create OAuth2 Credentials**
   - Go to Credentials → Create Credentials → OAuth 2.0 Client ID
   - Application type: Desktop application
   - Download JSON and extract client ID/secret

3. **Configure Environment**
   ```bash
   GMAIL_CLIENT_ID=your_client_id.apps.googleusercontent.com
   GMAIL_CLIENT_SECRET=your_client_secret
   ```

### Basic Usage
```bash
# Analyze mailbox (dry-run by default)
python email_cleanup.py analyze

# Show mailbox summary
python email_cleanup.py summary

# Clean up old emails (dry-run)
python email_cleanup.py cleanup-old --days 365

# Clean up large emails (dry-run)
python email_cleanup.py cleanup-large --min-size 10

# Clean up promotional emails (dry-run)
python email_cleanup.py cleanup-promo

# Clean up emails from specific sender (dry-run)
python email_cleanup.py cleanup-sender "noreply@example.com"
```

### Live Mode (Actual Cleanup)
```bash
# Run in live mode (actually delete emails)
python email_cleanup.py --live cleanup-old --days 730
python email_cleanup.py --live cleanup-large --min-size 25
python email_cleanup.py --live cleanup-promo
```

## 📊 Sample Analysis Output

```
📧 EMAIL ANALYSIS REPORT
==================================================

📊 SUMMARY
Total Emails: 15,847
Total Storage: 8.3 GB
Average Email Size: 547 KB

👥 TOP SENDERS BY COUNT
  noreply@github.com: 1,234 emails
  newsletter@medium.com: 987 emails
  notifications@linkedin.com: 756 emails
  alerts@aws.amazon.com: 543 emails
  no-reply@google.com: 432 emails

🧹 CLEANUP OPPORTUNITIES
  HIGH: Review 156 emails with large attachments
    Potential savings: 2.1 GB
  MEDIUM: Delete 3,421 emails older than 365 days
    Potential savings: 1.8 GB
  LOW: Clean up 2,108 promotional/newsletter emails
    Potential savings: 0.9 GB
```

## 🛠️ Configuration

### Environment Variables
```bash
# Gmail API Configuration
GMAIL_CLIENT_ID=your_gmail_client_id
GMAIL_CLIENT_SECRET=your_gmail_client_secret
GMAIL_REDIRECT_URI=http://localhost:8080/callback

# Application Settings
DEFAULT_PROVIDER=gmail
DRY_RUN=true
BACKUP_ENABLED=true
BACKUP_PATH=./backups
REPORTS_PATH=./reports

# Cleanup Settings
MAX_EMAILS_PER_BATCH=100
LARGE_ATTACHMENT_SIZE_MB=10
OLD_EMAIL_DAYS=365
```

### Command Line Options
```bash
# Provider selection
--provider gmail          # Use Gmail (default)
--provider outlook         # Use Outlook (coming soon)

# Execution mode
--dry-run                 # Preview mode (default)
--live                    # Execute actual changes

# Cleanup parameters
--days 365                # Age threshold for old emails
--min-size 10             # Size threshold in MB
```

## 📋 Cleanup Strategies

### 1. Storage Optimization
```bash
# Find and remove large attachments
python email_cleanup.py analyze
python email_cleanup.py cleanup-large --min-size 5

# Clean up old emails by year
python email_cleanup.py cleanup-old --days 1095  # 3 years
python email_cleanup.py cleanup-old --days 730   # 2 years
```

### 2. Promotional Cleanup
```bash
# Remove newsletter subscriptions
python email_cleanup.py cleanup-promo

# Target specific promotional senders
python email_cleanup.py cleanup-sender "noreply@retailer.com"
python email_cleanup.py cleanup-sender "newsletter@company.com"
```

### 3. Maintenance Automation
```bash
# Weekly cleanup routine
python email_cleanup.py --live cleanup-promo
python email_cleanup.py --live cleanup-old --days 365
python email_cleanup.py --live cleanup-large --min-size 20
```

## 🔒 Security & Privacy

### OAuth2 Authentication
- **No password storage** - Uses secure OAuth2 flow
- **Limited permissions** - Only requests necessary Gmail scopes
- **Token refresh** - Automatic credential renewal
- **Local storage** - Tokens stored locally, never transmitted

### Data Protection
- **Local processing** - All analysis done on your machine
- **Automatic backups** - JSON exports before any deletion
- **Dry-run default** - Safe preview mode prevents accidents
- **Selective permissions** - Minimal required API access

### Backup System
```bash
# Backups are automatically created in ./backups/
backups/
├── old_emails_365days_20241201_143022.json
├── large_emails_10mb_20241201_143155.json
└── promotional_emails_20241201_143301.json
```

## 📈 Use Cases

### Personal Email Management
- **Inbox zero** maintenance and organization
- **Storage quota** management for free accounts
- **Performance improvement** for large mailboxes
- **Privacy cleanup** removing old personal data

### Business Email Optimization
- **Compliance** with data retention policies
- **Cost reduction** for enterprise email storage
- **Performance** improvement for email clients
- **Security** cleanup of sensitive attachments

### Freelance/Consulting Services
- **Email cleanup** services for clients
- **Mailbox migration** preparation
- **Storage optimization** consulting
- **Email organization** automation

## 🔧 Development

### Project Structure
```
email-cleanup-tool/
├── providers/
│   ├── gmail_provider.py      # Gmail API integration
│   ├── outlook_provider.py    # Microsoft Graph (coming soon)
│   └── imap_provider.py       # Universal IMAP (coming soon)
├── core/
│   ├── email_analyzer.py      # Analysis engine
│   ├── cleanup_engine.py      # Cleanup operations
│   └── backup_manager.py      # Backup system
├── config/
│   ├── .env.example          # Configuration template
│   └── oauth_setup.py        # OAuth helper
├── reports/                   # Analysis reports
├── backups/                   # Email backups
└── email_cleanup.py          # Main CLI application
```

### Adding New Providers
```python
# Create new provider class
class OutlookProvider:
    def authenticate(self):
        # Implement OAuth2 for Microsoft Graph
        pass
    
    def search_emails(self, query):
        # Implement email search
        pass
    
    def delete_emails(self, message_ids):
        # Implement email deletion
        pass
```

### Custom Analysis
```python
# Extend EmailAnalyzer class
def custom_analysis(self, emails):
    # Add your custom analysis logic
    return analysis_results
```

## 🚀 Roadmap

### Phase 1 (Current)
- ✅ Gmail API integration
- ✅ Comprehensive email analysis
- ✅ Safe cleanup operations
- ✅ Backup system

### Phase 2 (Coming Soon)
- 🔄 Microsoft Outlook/Graph API support
- 🔄 IMAP universal provider
- 🔄 Web dashboard interface
- 🔄 Scheduled cleanup automation

### Phase 3 (Future)
- 📅 Email archiving system
- 📅 Advanced duplicate detection
- 📅 Machine learning categorization
- 📅 Multi-account management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## 📝 License

MIT License - See LICENSE file for details.

---

*Perfect for demonstrating API integration, data analysis, and automation skills to potential employers and clients.*