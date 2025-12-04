#!/usr/bin/env python3
"""
Gmail Provider - Gmail API integration for email cleanup
"""

import os
import json
import base64
from datetime import datetime
from typing import List, Dict, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

class GmailProvider:
    def __init__(self):
        # Gmail API scopes
        self.SCOPES = [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.modify'
        ]
        
        self.service = None
        self.credentials = None
        
        # Load configuration
        self.client_id = os.getenv('GMAIL_CLIENT_ID')
        self.client_secret = os.getenv('GMAIL_CLIENT_SECRET')
        self.redirect_uri = os.getenv('GMAIL_REDIRECT_URI', 'http://localhost:8080/callback')
        
        if not self.client_id or not self.client_secret:
            raise ValueError("Gmail API credentials not found in environment variables")
    
    def authenticate(self) -> bool:
        """Authenticate with Gmail API using OAuth2"""
        creds = None
        token_file = 'config/gmail_token.json'
        
        # Load existing token
        if os.path.exists(token_file):
            creds = Credentials.from_authorized_user_file(token_file, self.SCOPES)
        
        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Error refreshing token: {e}")
                    creds = None
            
            if not creds:
                # Create OAuth2 flow
                client_config = {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [self.redirect_uri]
                    }
                }
                
                flow = InstalledAppFlow.from_client_config(client_config, self.SCOPES)
                creds = flow.run_local_server(port=8080)
            
            # Save credentials for next run
            os.makedirs('config', exist_ok=True)
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.credentials = creds
        self.service = build('gmail', 'v1', credentials=creds)
        
        print("✅ Gmail authentication successful")
        return True
    
    def get_mailbox_info(self) -> Dict:
        """Get basic mailbox information"""
        try:
            profile = self.service.users().getProfile(userId='me').execute()
            
            return {
                'email_address': profile['emailAddress'],
                'total_messages': profile['messagesTotal'],
                'total_threads': profile['threadsTotal'],
                'history_id': profile['historyId']
            }
        except HttpError as e:
            print(f"Error getting mailbox info: {e}")
            return {}
    
    def search_emails(self, query: str = '', max_results: int = 1000) -> List[str]:
        """Search for emails using Gmail search syntax"""
        try:
            print(f"🔍 Searching emails with query: '{query}'")
            
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            message_ids = [msg['id'] for msg in messages]
            
            print(f"Found {len(message_ids)} emails")
            return message_ids
            
        except HttpError as e:
            print(f"Error searching emails: {e}")
            return []
    
    def get_email_details(self, message_id: str) -> Dict:
        """Get detailed information about a specific email"""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = {}
            for header in message['payload'].get('headers', []):
                headers[header['name'].lower()] = header['value']
            
            # Extract attachments
            attachments = []
            if 'parts' in message['payload']:
                attachments = self._extract_attachments(message['payload']['parts'])
            
            # Calculate email size
            size = int(message.get('sizeEstimate', 0))
            
            return {
                'id': message_id,
                'thread_id': message['threadId'],
                'subject': headers.get('subject', 'No Subject'),
                'sender': headers.get('from', 'Unknown'),
                'recipient': headers.get('to', 'Unknown'),
                'date': headers.get('date', ''),
                'size': size,
                'labels': message.get('labelIds', []),
                'attachments': attachments,
                'snippet': message.get('snippet', ''),
                'has_attachments': len(attachments) > 0
            }
            
        except HttpError as e:
            print(f"Error getting email details for {message_id}: {e}")
            return {}
    
    def _extract_attachments(self, parts: List[Dict]) -> List[Dict]:
        """Extract attachment information from email parts"""
        attachments = []
        
        for part in parts:
            # Check if part has attachment
            if part.get('filename') and part['body'].get('attachmentId'):
                attachments.append({
                    'filename': part['filename'],
                    'mime_type': part['mimeType'],
                    'size': part['body'].get('size', 0),
                    'attachment_id': part['body']['attachmentId']
                })
            
            # Recursively check nested parts
            if 'parts' in part:
                attachments.extend(self._extract_attachments(part['parts']))
        
        return attachments
    
    def get_emails_batch(self, message_ids: List[str], batch_size: int = 100) -> List[Dict]:
        """Get email details in batches for better performance"""
        emails = []
        
        print(f"📥 Fetching {len(message_ids)} emails in batches of {batch_size}")
        
        for i in range(0, len(message_ids), batch_size):
            batch = message_ids[i:i + batch_size]
            print(f"Processing batch {i//batch_size + 1}/{(len(message_ids)-1)//batch_size + 1}")
            
            for message_id in batch:
                email_details = self.get_email_details(message_id)
                if email_details:
                    emails.append(email_details)
        
        return emails
    
    def delete_emails(self, message_ids: List[str], permanent: bool = False) -> bool:
        """Delete emails (move to trash or permanent delete)"""
        if not message_ids:
            return True
        
        try:
            print(f"🗑️  {'Permanently deleting' if permanent else 'Moving to trash'} {len(message_ids)} emails")
            
            if permanent:
                # Permanent delete
                for message_id in message_ids:
                    self.service.users().messages().delete(
                        userId='me',
                        id=message_id
                    ).execute()
            else:
                # Move to trash
                for message_id in message_ids:
                    self.service.users().messages().trash(
                        userId='me',
                        id=message_id
                    ).execute()
            
            print(f"✅ Successfully processed {len(message_ids)} emails")
            return True
            
        except HttpError as e:
            print(f"Error deleting emails: {e}")
            return False
    
    def add_labels(self, message_ids: List[str], label_ids: List[str]) -> bool:
        """Add labels to emails"""
        try:
            body = {
                'ids': message_ids,
                'addLabelIds': label_ids
            }
            
            self.service.users().messages().batchModify(
                userId='me',
                body=body
            ).execute()
            
            print(f"✅ Added labels to {len(message_ids)} emails")
            return True
            
        except HttpError as e:
            print(f"Error adding labels: {e}")
            return False
    
    def remove_labels(self, message_ids: List[str], label_ids: List[str]) -> bool:
        """Remove labels from emails"""
        try:
            body = {
                'ids': message_ids,
                'removeLabelIds': label_ids
            }
            
            self.service.users().messages().batchModify(
                userId='me',
                body=body
            ).execute()
            
            print(f"✅ Removed labels from {len(message_ids)} emails")
            return True
            
        except HttpError as e:
            print(f"Error removing labels: {e}")
            return False
    
    def get_labels(self) -> List[Dict]:
        """Get all available labels"""
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            
            return [{
                'id': label['id'],
                'name': label['name'],
                'type': label['type']
            } for label in labels]
            
        except HttpError as e:
            print(f"Error getting labels: {e}")
            return []
    
    def search_by_sender(self, sender: str, max_results: int = 1000) -> List[str]:
        """Search emails by sender"""
        query = f"from:{sender}"
        return self.search_emails(query, max_results)
    
    def search_by_date_range(self, start_date: str, end_date: str = None, max_results: int = 1000) -> List[str]:
        """Search emails by date range (YYYY/MM/DD format)"""
        query = f"after:{start_date}"
        if end_date:
            query += f" before:{end_date}"
        return self.search_emails(query, max_results)
    
    def search_large_emails(self, min_size_mb: int = 10, max_results: int = 1000) -> List[str]:
        """Search for emails larger than specified size"""
        # Gmail uses bytes for size search
        size_bytes = min_size_mb * 1024 * 1024
        query = f"larger:{size_bytes}"
        return self.search_emails(query, max_results)
    
    def search_with_attachments(self, max_results: int = 1000) -> List[str]:
        """Search for emails with attachments"""
        query = "has:attachment"
        return self.search_emails(query, max_results)
    
    def search_promotional_emails(self, max_results: int = 1000) -> List[str]:
        """Search for promotional/newsletter emails"""
        # Gmail automatically categorizes promotional emails
        query = "category:promotions"
        return self.search_emails(query, max_results)
    
    def get_storage_quota(self) -> Dict:
        """Get Gmail storage quota information"""
        try:
            # Note: This requires additional API access
            # For now, return estimated based on email count
            mailbox_info = self.get_mailbox_info()
            
            return {
                'total_messages': mailbox_info.get('total_messages', 0),
                'estimated_usage_gb': 'Not available via API',
                'note': 'Use Google Account storage page for accurate quota info'
            }
            
        except Exception as e:
            print(f"Error getting storage quota: {e}")
            return {}