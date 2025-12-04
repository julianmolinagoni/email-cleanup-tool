#!/usr/bin/env python3
"""
Email Analysis Engine
Analyzes email patterns, storage usage, and identifies cleanup opportunities
"""

import os
import re
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Any
import pandas as pd
from tabulate import tabulate

class EmailAnalyzer:
    def __init__(self):
        self.analysis_results = {}
        self.email_data = []
        
    def analyze_emails(self, emails: List[Dict]) -> Dict[str, Any]:
        """Perform comprehensive email analysis"""
        print("🔍 Analyzing email patterns...")
        
        # Store email data for analysis
        self.email_data = emails
        
        # Run all analysis functions
        analysis = {
            'total_emails': len(emails),
            'storage_analysis': self._analyze_storage(emails),
            'sender_analysis': self._analyze_senders(emails),
            'date_analysis': self._analyze_dates(emails),
            'attachment_analysis': self._analyze_attachments(emails),
            'duplicate_analysis': self._find_duplicates(emails),
            'cleanup_opportunities': self._identify_cleanup_opportunities(emails)
        }
        
        self.analysis_results = analysis
        return analysis
    
    def _analyze_storage(self, emails: List[Dict]) -> Dict[str, Any]:
        """Analyze storage usage patterns"""
        total_size = 0
        size_by_year = defaultdict(int)
        large_emails = []
        
        for email in emails:
            size = email.get('size', 0)
            total_size += size
            
            # Group by year
            date = email.get('date')
            if date:
                try:
                    year = datetime.fromisoformat(date.replace('Z', '+00:00')).year
                    size_by_year[year] += size
                except:
                    pass
            
            # Track large emails (>5MB)
            if size > 5 * 1024 * 1024:  # 5MB in bytes
                large_emails.append({
                    'subject': email.get('subject', 'No Subject')[:50],
                    'sender': email.get('sender', 'Unknown'),
                    'size_mb': round(size / (1024 * 1024), 2),
                    'date': email.get('date', 'Unknown')
                })
        
        return {
            'total_size_gb': round(total_size / (1024**3), 2),
            'average_size_kb': round(total_size / len(emails) / 1024, 2) if emails else 0,
            'size_by_year': dict(size_by_year),
            'large_emails': sorted(large_emails, key=lambda x: x['size_mb'], reverse=True)[:20]
        }
    
    def _analyze_senders(self, emails: List[Dict]) -> Dict[str, Any]:
        """Analyze email senders and identify top senders"""
        sender_counts = Counter()
        sender_sizes = defaultdict(int)
        promotional_senders = []
        
        # Patterns that indicate promotional/marketing emails
        promo_patterns = [
            r'noreply@',
            r'no-reply@',
            r'newsletter@',
            r'marketing@',
            r'promo@',
            r'deals@',
            r'offers@',
            r'unsubscribe'
        ]
        
        for email in emails:
            sender = email.get('sender', 'Unknown').lower()
            subject = email.get('subject', '').lower()
            size = email.get('size', 0)
            
            sender_counts[sender] += 1
            sender_sizes[sender] += size
            
            # Check for promotional patterns
            is_promotional = any(re.search(pattern, sender) for pattern in promo_patterns)
            if is_promotional or 'unsubscribe' in subject:
                promotional_senders.append(sender)
        
        # Get top senders by count and size
        top_by_count = sender_counts.most_common(20)
        top_by_size = sorted(sender_sizes.items(), key=lambda x: x[1], reverse=True)[:20]
        
        return {
            'unique_senders': len(sender_counts),
            'top_senders_by_count': [(sender, count) for sender, count in top_by_count],
            'top_senders_by_size': [(sender, round(size/(1024**2), 2)) for sender, size in top_by_size],
            'promotional_senders': list(set(promotional_senders))[:50],  # Unique promotional senders
            'avg_emails_per_sender': round(len(emails) / len(sender_counts), 2) if sender_counts else 0
        }
    
    def _analyze_dates(self, emails: List[Dict]) -> Dict[str, Any]:
        """Analyze email date patterns"""
        emails_by_month = defaultdict(int)
        emails_by_year = defaultdict(int)
        old_emails = []
        
        cutoff_date = datetime.now() - timedelta(days=int(os.getenv('OLD_EMAIL_DAYS', 365)))
        
        for email in emails:
            date_str = email.get('date')
            if not date_str:
                continue
                
            try:
                # Parse ISO format date
                email_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                
                # Group by month and year
                month_key = email_date.strftime('%Y-%m')
                emails_by_month[month_key] += 1
                emails_by_year[email_date.year] += 1
                
                # Check if email is old
                if email_date < cutoff_date:
                    old_emails.append({
                        'subject': email.get('subject', 'No Subject')[:50],
                        'sender': email.get('sender', 'Unknown'),
                        'date': email_date.strftime('%Y-%m-%d'),
                        'size_mb': round(email.get('size', 0) / (1024**2), 2)
                    })
                    
            except Exception as e:
                continue
        
        return {
            'emails_by_year': dict(emails_by_year),
            'emails_by_month': dict(sorted(emails_by_month.items())[-12:]),  # Last 12 months
            'old_emails_count': len(old_emails),
            'old_emails_sample': old_emails[:20]  # Sample of old emails
        }
    
    def _analyze_attachments(self, emails: List[Dict]) -> Dict[str, Any]:
        """Analyze email attachments"""
        emails_with_attachments = 0
        total_attachment_size = 0
        attachment_types = Counter()
        large_attachments = []
        
        large_size_threshold = int(os.getenv('LARGE_ATTACHMENT_SIZE_MB', 10)) * 1024 * 1024
        
        for email in emails:
            attachments = email.get('attachments', [])
            if attachments:
                emails_with_attachments += 1
                
                for attachment in attachments:
                    size = attachment.get('size', 0)
                    filename = attachment.get('filename', 'unknown')
                    
                    total_attachment_size += size
                    
                    # Get file extension
                    ext = filename.split('.')[-1].lower() if '.' in filename else 'no_ext'
                    attachment_types[ext] += 1
                    
                    # Track large attachments
                    if size > large_size_threshold:
                        large_attachments.append({
                            'filename': filename,
                            'size_mb': round(size / (1024**2), 2),
                            'email_subject': email.get('subject', 'No Subject')[:50],
                            'sender': email.get('sender', 'Unknown'),
                            'date': email.get('date', 'Unknown')
                        })
        
        return {
            'emails_with_attachments': emails_with_attachments,
            'attachment_percentage': round(emails_with_attachments / len(emails) * 100, 2) if emails else 0,
            'total_attachment_size_gb': round(total_attachment_size / (1024**3), 2),
            'common_attachment_types': attachment_types.most_common(10),
            'large_attachments': sorted(large_attachments, key=lambda x: x['size_mb'], reverse=True)[:20]
        }
    
    def _find_duplicates(self, emails: List[Dict]) -> Dict[str, Any]:
        """Find duplicate emails based on subject and sender"""
        subject_sender_pairs = defaultdict(list)
        exact_duplicates = []
        
        for i, email in enumerate(emails):
            subject = email.get('subject', '').strip().lower()
            sender = email.get('sender', '').lower()
            
            # Create a key for grouping
            key = f"{sender}::{subject}"
            subject_sender_pairs[key].append((i, email))
        
        # Find groups with multiple emails (potential duplicates)
        duplicate_groups = {k: v for k, v in subject_sender_pairs.items() if len(v) > 1}
        
        # Calculate potential savings
        total_duplicate_size = 0
        for group in duplicate_groups.values():
            # Keep the first email, count others as duplicates
            for _, email in group[1:]:
                total_duplicate_size += email.get('size', 0)
        
        return {
            'duplicate_groups': len(duplicate_groups),
            'total_duplicates': sum(len(group) - 1 for group in duplicate_groups.values()),
            'potential_savings_gb': round(total_duplicate_size / (1024**3), 2),
            'sample_duplicates': [
                {
                    'subject': group[0][1].get('subject', 'No Subject')[:50],
                    'sender': group[0][1].get('sender', 'Unknown'),
                    'count': len(group)
                }
                for group in list(duplicate_groups.values())[:10]
            ]
        }
    
    def _identify_cleanup_opportunities(self, emails: List[Dict]) -> List[Dict[str, Any]]:
        """Identify specific cleanup opportunities"""
        opportunities = []
        
        # Opportunity 1: Old emails
        old_cutoff = datetime.now() - timedelta(days=int(os.getenv('OLD_EMAIL_DAYS', 365)))
        old_emails = [e for e in emails if self._parse_date(e.get('date')) and 
                     self._parse_date(e.get('date')) < old_cutoff]
        
        if old_emails:
            old_size = sum(e.get('size', 0) for e in old_emails)
            opportunities.append({
                'type': 'OLD_EMAILS',
                'priority': 'MEDIUM',
                'count': len(old_emails),
                'size_gb': round(old_size / (1024**3), 2),
                'description': f"Delete {len(old_emails)} emails older than {os.getenv('OLD_EMAIL_DAYS', 365)} days",
                'action': 'cleanup old --days 365'
            })
        
        # Opportunity 2: Large attachments
        large_threshold = int(os.getenv('LARGE_ATTACHMENT_SIZE_MB', 10)) * 1024 * 1024
        large_attachment_emails = []
        for email in emails:
            for attachment in email.get('attachments', []):
                if attachment.get('size', 0) > large_threshold:
                    large_attachment_emails.append(email)
                    break
        
        if large_attachment_emails:
            large_size = sum(e.get('size', 0) for e in large_attachment_emails)
            opportunities.append({
                'type': 'LARGE_ATTACHMENTS',
                'priority': 'HIGH',
                'count': len(large_attachment_emails),
                'size_gb': round(large_size / (1024**3), 2),
                'description': f"Review {len(large_attachment_emails)} emails with large attachments",
                'action': 'cleanup attachments --min-size 10MB'
            })
        
        # Opportunity 3: Promotional emails
        if hasattr(self, 'analysis_results') and 'sender_analysis' in self.analysis_results:
            promo_senders = self.analysis_results['sender_analysis'].get('promotional_senders', [])
            promo_emails = [e for e in emails if e.get('sender', '').lower() in promo_senders]
            
            if promo_emails:
                promo_size = sum(e.get('size', 0) for e in promo_emails)
                opportunities.append({
                    'type': 'PROMOTIONAL_EMAILS',
                    'priority': 'LOW',
                    'count': len(promo_emails),
                    'size_gb': round(promo_size / (1024**3), 2),
                    'description': f"Clean up {len(promo_emails)} promotional/newsletter emails",
                    'action': 'cleanup promotional'
                })
        
        return sorted(opportunities, key=lambda x: {'HIGH': 3, 'MEDIUM': 2, 'LOW': 1}[x['priority']], reverse=True)
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string to datetime object"""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            return None
    
    def generate_report(self) -> str:
        """Generate a formatted analysis report"""
        if not self.analysis_results:
            return "No analysis data available"
        
        report = []
        report.append("📧 EMAIL ANALYSIS REPORT")
        report.append("=" * 50)
        
        # Summary
        total = self.analysis_results['total_emails']
        storage = self.analysis_results['storage_analysis']
        report.append(f"\n📊 SUMMARY")
        report.append(f"Total Emails: {total:,}")
        report.append(f"Total Storage: {storage['total_size_gb']} GB")
        report.append(f"Average Email Size: {storage['average_size_kb']} KB")
        
        # Top senders
        senders = self.analysis_results['sender_analysis']
        report.append(f"\n👥 TOP SENDERS BY COUNT")
        for sender, count in senders['top_senders_by_count'][:5]:
            report.append(f"  {sender}: {count} emails")
        
        # Cleanup opportunities
        opportunities = self.analysis_results['cleanup_opportunities']
        if opportunities:
            report.append(f"\n🧹 CLEANUP OPPORTUNITIES")
            for opp in opportunities:
                report.append(f"  {opp['priority']}: {opp['description']}")
                report.append(f"    Potential savings: {opp['size_gb']} GB")
        
        return "\n".join(report)
    
    def export_to_csv(self, filepath: str):
        """Export analysis results to CSV"""
        if not self.email_data:
            print("No email data to export")
            return
        
        # Convert email data to DataFrame
        df_data = []
        for email in self.email_data:
            df_data.append({
                'subject': email.get('subject', ''),
                'sender': email.get('sender', ''),
                'date': email.get('date', ''),
                'size_mb': round(email.get('size', 0) / (1024**2), 2),
                'has_attachments': len(email.get('attachments', [])) > 0,
                'attachment_count': len(email.get('attachments', []))
            })
        
        df = pd.DataFrame(df_data)
        df.to_csv(filepath, index=False)
        print(f"📄 Analysis exported to: {filepath}")