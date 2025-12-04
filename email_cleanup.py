#!/usr/bin/env python3
"""
Email Cleanup Tool - Main CLI Application
Multi-provider email management and cleanup automation
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import click
from dotenv import load_dotenv
from colorama import init, Fore, Style
from tabulate import tabulate
from tqdm import tqdm

# Import our modules
from providers.gmail_provider import GmailProvider
from core.email_analyzer import EmailAnalyzer

# Initialize colorama for cross-platform colored output
init()

class EmailCleanupTool:
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        self.dry_run = os.getenv('DRY_RUN', 'true').lower() == 'true'
        self.backup_enabled = os.getenv('BACKUP_ENABLED', 'true').lower() == 'true'
        self.backup_path = os.getenv('BACKUP_PATH', './backups')
        self.reports_path = os.getenv('REPORTS_PATH', './reports')
        self.max_batch_size = int(os.getenv('MAX_EMAILS_PER_BATCH', 100))
        
        # Initialize provider
        self.provider = None
        self.analyzer = EmailAnalyzer()
        
        # Ensure directories exist
        os.makedirs(self.backup_path, exist_ok=True)
        os.makedirs(self.reports_path, exist_ok=True)
    
    def connect_provider(self, provider_type: str = 'gmail') -> bool:
        """Connect to email provider"""
        try:
            if provider_type.lower() == 'gmail':
                self.provider = GmailProvider()
                return self.provider.authenticate()
            else:
                print(f"{Fore.RED}Provider '{provider_type}' not yet implemented{Style.RESET_ALL}")
                return False
        except Exception as e:
            print(f"{Fore.RED}Error connecting to {provider_type}: {e}{Style.RESET_ALL}")
            return False
    
    def analyze_mailbox(self) -> Dict:
        """Perform comprehensive mailbox analysis"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return {}
        
        print(f"{Fore.CYAN}📊 Starting mailbox analysis...{Style.RESET_ALL}")
        
        # Get mailbox info
        mailbox_info = self.provider.get_mailbox_info()
        print(f"📧 Email Address: {mailbox_info.get('email_address', 'Unknown')}")
        print(f"📈 Total Messages: {mailbox_info.get('total_messages', 0):,}")
        
        # Search for all emails (limited sample for analysis)
        print(f"\n{Fore.YELLOW}Fetching email sample for analysis...{Style.RESET_ALL}")
        message_ids = self.provider.search_emails('', max_results=1000)
        
        if not message_ids:
            print(f"{Fore.RED}No emails found{Style.RESET_ALL}")
            return {}
        
        # Get email details
        emails = self.provider.get_emails_batch(message_ids, self.max_batch_size)
        
        # Perform analysis
        analysis = self.analyzer.analyze_emails(emails)
        
        # Save analysis report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = os.path.join(self.reports_path, f'mailbox_analysis_{timestamp}.json')
        
        with open(report_file, 'w') as f:
            json.dump(analysis, f, indent=2, default=str)
        
        print(f"\n{Fore.GREEN}📄 Analysis saved to: {report_file}{Style.RESET_ALL}")
        
        return analysis
    
    def cleanup_old_emails(self, days: int = 365, dry_run: bool = None) -> bool:
        """Clean up emails older than specified days"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return False
        
        dry_run = dry_run if dry_run is not None else self.dry_run
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y/%m/%d')
        
        print(f"{Fore.CYAN}🗓️  Cleaning emails older than {days} days (before {cutoff_date}){Style.RESET_ALL}")
        print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
        
        # Search for old emails
        message_ids = self.provider.search_by_date_range('1970/01/01', cutoff_date, max_results=5000)
        
        if not message_ids:
            print(f"{Fore.GREEN}No old emails found{Style.RESET_ALL}")
            return True
        
        print(f"Found {len(message_ids)} old emails")
        
        if dry_run:
            print(f"{Fore.YELLOW}DRY RUN: Would delete {len(message_ids)} emails{Style.RESET_ALL}")
            return True
        
        # Backup before deletion if enabled
        if self.backup_enabled:
            self._backup_emails(message_ids, f'old_emails_{days}days')
        
        # Delete emails
        return self.provider.delete_emails(message_ids, permanent=False)
    
    def cleanup_large_emails(self, min_size_mb: int = 10, dry_run: bool = None) -> bool:
        """Clean up emails with large attachments"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return False
        
        dry_run = dry_run if dry_run is not None else self.dry_run
        
        print(f"{Fore.CYAN}📎 Finding emails larger than {min_size_mb}MB{Style.RESET_ALL}")
        print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
        
        # Search for large emails
        message_ids = self.provider.search_large_emails(min_size_mb, max_results=1000)
        
        if not message_ids:
            print(f"{Fore.GREEN}No large emails found{Style.RESET_ALL}")
            return True
        
        # Get details for review
        emails = self.provider.get_emails_batch(message_ids[:50])  # Sample for review
        
        print(f"\\nFound {len(message_ids)} large emails. Sample:")
        table_data = []
        for email in emails[:10]:
            table_data.append([
                email['subject'][:50],
                email['sender'][:30],
                f"{email['size'] / (1024**2):.1f} MB",
                email['date'][:10]
            ])
        
        print(tabulate(table_data, headers=['Subject', 'Sender', 'Size', 'Date'], tablefmt='grid'))
        
        if dry_run:
            print(f"{Fore.YELLOW}DRY RUN: Would process {len(message_ids)} large emails{Style.RESET_ALL}")
            return True
        
        # Interactive confirmation for large emails
        if not click.confirm(f"Delete {len(message_ids)} large emails?"):
            print("Operation cancelled")
            return False
        
        # Backup before deletion
        if self.backup_enabled:
            self._backup_emails(message_ids, f'large_emails_{min_size_mb}mb')
        
        return self.provider.delete_emails(message_ids, permanent=False)
    
    def cleanup_by_sender(self, sender: str, dry_run: bool = None) -> bool:
        """Clean up all emails from a specific sender"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return False
        
        dry_run = dry_run if dry_run is not None else self.dry_run
        
        print(f"{Fore.CYAN}👤 Cleaning emails from: {sender}{Style.RESET_ALL}")
        print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
        
        # Search emails from sender
        message_ids = self.provider.search_by_sender(sender, max_results=5000)
        
        if not message_ids:
            print(f"{Fore.GREEN}No emails found from {sender}{Style.RESET_ALL}")
            return True
        
        print(f"Found {len(message_ids)} emails from {sender}")
        
        if dry_run:
            print(f"{Fore.YELLOW}DRY RUN: Would delete {len(message_ids)} emails{Style.RESET_ALL}")
            return True
        
        # Backup before deletion
        if self.backup_enabled:
            safe_sender = sender.replace('@', '_at_').replace('.', '_')
            self._backup_emails(message_ids, f'sender_{safe_sender}')
        
        return self.provider.delete_emails(message_ids, permanent=False)
    
    def cleanup_promotional(self, dry_run: bool = None) -> bool:
        """Clean up promotional/newsletter emails"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return False
        
        dry_run = dry_run if dry_run is not None else self.dry_run
        
        print(f"{Fore.CYAN}📢 Cleaning promotional emails{Style.RESET_ALL}")
        print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
        
        # Search promotional emails
        message_ids = self.provider.search_promotional_emails(max_results=2000)
        
        if not message_ids:
            print(f"{Fore.GREEN}No promotional emails found{Style.RESET_ALL}")
            return True
        
        print(f"Found {len(message_ids)} promotional emails")
        
        if dry_run:
            print(f"{Fore.YELLOW}DRY RUN: Would delete {len(message_ids)} emails{Style.RESET_ALL}")
            return True
        
        # Backup before deletion
        if self.backup_enabled:
            self._backup_emails(message_ids, 'promotional_emails')
        
        return self.provider.delete_emails(message_ids, permanent=False)
    
    def _backup_emails(self, message_ids: List[str], backup_name: str):
        """Backup emails before deletion"""
        print(f"{Fore.YELLOW}💾 Creating backup: {backup_name}{Style.RESET_ALL}")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(self.backup_path, f'{backup_name}_{timestamp}.json')
        
        # Get email details for backup
        emails = self.provider.get_emails_batch(message_ids[:100])  # Limit backup size
        
        backup_data = {
            'backup_date': datetime.now().isoformat(),
            'backup_name': backup_name,
            'email_count': len(message_ids),
            'emails_backed_up': len(emails),
            'emails': emails
        }
        
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        print(f"📄 Backup saved: {backup_file}")
    
    def show_mailbox_summary(self):
        """Display mailbox summary"""
        if not self.provider:
            print(f"{Fore.RED}No email provider connected{Style.RESET_ALL}")
            return
        
        mailbox_info = self.provider.get_mailbox_info()
        
        print(f"\\n{Fore.CYAN}📧 MAILBOX SUMMARY{Style.RESET_ALL}")
        print("=" * 40)
        print(f"Email Address: {mailbox_info.get('email_address', 'Unknown')}")
        print(f"Total Messages: {mailbox_info.get('total_messages', 0):,}")
        print(f"Total Threads: {mailbox_info.get('total_threads', 0):,}")
        
        # Get storage info
        storage_info = self.provider.get_storage_quota()
        if storage_info:
            print(f"Storage Usage: {storage_info.get('estimated_usage_gb', 'Unknown')}")

# CLI Commands
@click.group()
@click.option('--provider', default='gmail', help='Email provider (gmail, outlook)')
@click.option('--dry-run/--live', default=True, help='Run in dry-run mode')
@click.pass_context
def cli(ctx, provider, dry_run):
    """Email Cleanup Tool - Automated email management and cleanup"""
    ctx.ensure_object(dict)
    
    # Initialize tool
    tool = EmailCleanupTool()
    tool.dry_run = dry_run
    
    # Connect to provider
    if not tool.connect_provider(provider):
        print(f"{Fore.RED}Failed to connect to {provider}{Style.RESET_ALL}")
        sys.exit(1)
    
    ctx.obj['tool'] = tool

@cli.command()
@click.pass_context
def analyze(ctx):
    """Analyze mailbox and generate cleanup recommendations"""
    tool = ctx.obj['tool']
    
    analysis = tool.analyze_mailbox()
    if analysis:
        # Display summary
        print(f"\\n{tool.analyzer.generate_report()}")

@cli.command()
@click.option('--days', default=365, help='Delete emails older than N days')
@click.pass_context
def cleanup_old(ctx, days):
    """Clean up old emails"""
    tool = ctx.obj['tool']
    tool.cleanup_old_emails(days)

@cli.command()
@click.option('--min-size', default=10, help='Minimum size in MB')
@click.pass_context
def cleanup_large(ctx, min_size):
    """Clean up emails with large attachments"""
    tool = ctx.obj['tool']
    tool.cleanup_large_emails(min_size)

@cli.command()
@click.argument('sender')
@click.pass_context
def cleanup_sender(ctx, sender):
    """Clean up emails from specific sender"""
    tool = ctx.obj['tool']
    tool.cleanup_by_sender(sender)

@cli.command()
@click.pass_context
def cleanup_promo(ctx):
    """Clean up promotional/newsletter emails"""
    tool = ctx.obj['tool']
    tool.cleanup_promotional()

@cli.command()
@click.pass_context
def summary(ctx):
    """Show mailbox summary"""
    tool = ctx.obj['tool']
    tool.show_mailbox_summary()

if __name__ == '__main__':
    cli()