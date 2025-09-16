"""
Markdown to Google Docs Converter

This script converts markdown meeting notes into a well-formatted Google Doc
using the Google Docs API.

Author: Eruck Emmanuel
Date: September 2025
"""

import re
from typing import List, Dict, Any, Tuple
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pickle
import os


class MarkdownToGoogleDocsConverter:
    """
    A class to convert markdown text into a well-formatted Google Doc using the Google Docs API.
    """
    
    def __init__(self, credentials_path: str = None):
        """
        Initialize the converter with Google API credentials.
        
        Args:
            credentials_path (str): Path to the credentials JSON file
        """
        self.credentials_path = credentials_path
        self.service = None
        self.document_id = None
        
    
    def authenticate(self) -> bool:
        """
        Authenticate with Google APIs using OAuth2.
        
        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            SCOPES = ['https://www.googleapis.com/auth/documents']
            creds = None
            
            # Check if token.pickle exists (saved credentials)
            if os.path.exists('token.pickle'):
                with open('token.pickle', 'rb') as token:
                    creds = pickle.load(token)
            
            # If there are no valid credentials, request authorization
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.credentials_path:
                        raise ValueError("Credentials path is required for initial authentication")
                    
                    flow = Flow.from_client_secrets_file(
                        self.credentials_path, SCOPES)
                    
                    # Try to use local server flow (works for both local and Colab)
                    try:
                        print("Starting OAuth flow...")
                        print("Your browser will open automatically for authentication")
                        print("If the browser doesn't open, copy the URL that appears")
                        
                        # Use local server flow - this works in most environments
                        creds = flow.run_local_server(
                            port=9081,
                            prompt='consent',
                            open_browser=True
                        )
                        
                    except Exception as local_server_error:
                        print(f"Local server flow failed: {local_server_error}")
                        print("Falling back to manual authorization flow...")
                        
                        # Fallback to manual flow
                        flow.redirect_uri = 'http://localhost:9081'
                        auth_url, _ = flow.authorization_url(prompt='consent')
                        
                        print(f'\nPlease visit this URL to authorize the application:')
                        print(f'{auth_url}')
                        print(f'\nInstructions:')
                        print(f'1. Click the link above (or copy/paste into browser)')
                        print(f'2. Sign in to Google and grant permissions')
                        print(f'3. You will see "This site can\'t be reached" - that\'s normal!')
                        print(f'4. Copy the FULL URL from the address bar')
                        print(f'5. Paste it below')
                        
                        response_url = input('\nPaste the full redirect URL here: ').strip()
                        
                        if 'code=' not in response_url:
                            raise ValueError("Invalid URL. Please copy the full URL from the browser address bar.")
                        
                        # Extract code from URL
                        import urllib.parse as urlparse
                        parsed_url = urlparse.urlparse(response_url)
                        code = urlparse.parse_qs(parsed_url.query).get('code', [None])[0]
                        
                        if not code:
                            raise ValueError("Could not extract authorization code from URL.")
                        
                        flow.fetch_token(code=code)
                        creds = flow.credentials
                
                # Save credentials for next run
                with open('token.pickle', 'wb') as token:
                    pickle.dump(creds, token)
            
            # Build the service
            self.service = build('docs', 'v1', credentials=creds)
            return True
            
        except Exception as e:
            print(f"Authentication failed: {str(e)}")
            return False
    
    def create_document(self, title: str) -> str:
        """
        Create a new Google Doc.
        
        Args:
            title (str): Title of the document
            
        Returns:
            str: Document ID of the created document
        """
        try:
            document = {
                'title': title
            }
            
            doc = self.service.documents().create(body=document).execute()
            self.document_id = doc.get('documentId')
            print(f'Created document with ID: {self.document_id}')
            print(f'Document URL: https://docs.google.com/document/d/{self.document_id}/edit')
            
            return self.document_id
            
        except HttpError as error:
            print(f'An error occurred creating the document: {error}')
            return None
    
    def parse_markdown(self, markdown_text: str) -> List[Dict[str, Any]]:
        """
        Parse markdown text into structured elements.
        
        Args:
            markdown_text (str): The markdown text to parse
            
        Returns:
            List[Dict]: List of parsed elements with type and content
        """
        elements = []
        lines = markdown_text.strip().split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].rstrip()
            
            # Skip empty lines
            if not line:
                i += 1
                continue
            
            # H1
            if line.startswith('# '):
                elements.append({
                    'type': 'heading1',
                    'content': line[2:].strip()
                })
            
            # H2
            elif line.startswith('## '):
                elements.append({
                    'type': 'heading2',
                    'content': line[3:].strip()
                })
            
            # H3
            elif line.startswith('### '):
                elements.append({
                    'type': 'heading3',
                    'content': line[4:].strip()
                })
            
            # Bullets
            elif line.startswith('* ') or line.startswith('- '):
                bullet_items, i = self._parse_bullet_list(lines, i)
                elements.extend(bullet_items)
                continue
            
            # Horizontal rule
            elif line.startswith('---'):
                elements.append({
                    'type': 'separator',
                    'content': '---'
                })
            
            # Text
            else:
                elements.append({
                    'type': 'text',
                    'content': line
                })
            
            i += 1
        
        return elements
    
    def _parse_bullet_list(self, lines: List[str], start_index: int) -> Tuple[List[Dict], int]:
        """
        Parse a bullet list with proper nesting.
        
        Args:
            lines (List[str]): All lines of text
            start_index (int): Starting index for parsing
            
        Returns:
            Tuple[List[Dict], int]: Parsed bullet items and next index
        """
        bullet_items = []
        i = start_index
        
        while i < len(lines):
            line = lines[i].rstrip()
            
            if not line:
                i += 1
                continue
            
            # Check for bullet points with different indentation levels
            if line.startswith('* ') or line.startswith('- '):
                # Level 1 bullet
                content = line[2:].strip()
                
                # Check for checkbox
                if content.startswith('[ ]'):
                    bullet_items.append({
                        'type': 'checkbox',
                        'content': content[3:].strip(),
                        'level': 1,
                        'checked': False
                    })
                else:
                    bullet_items.append({
                        'type': 'bullet',
                        'content': content,
                        'level': 1
                    })
            
            elif line.startswith('  * ') or line.startswith('  - '):
                # Level 2 bullet
                content = line[4:].strip()
                bullet_items.append({
                    'type': 'bullet',
                    'content': content,
                    'level': 2
                })
            
            elif line.startswith('    * ') or line.startswith('    - '):
                # Level 3 bullet
                content = line[6:].strip()
                bullet_items.append({
                    'type': 'bullet',
                    'content': content,
                    'level': 3
                })
            
            else:
                # Not a bullet point, break out of loop
                break
            
            i += 1
        
        return bullet_items, i
    
    def _extract_assignees(self, text: str) -> List[str]:
        """
        Extract assignee mentions (@name) from text.
        
        Args:
            text (str): Text to search for assignees
            
        Returns:
            List[str]: List of assignee usernames without '@'
        """
        assignee_pattern = r'@(\w+)'
        assignees = re.findall(assignee_pattern, text)
        return assignees
    
    def format_document(self, elements: List[Dict[str, Any]]) -> bool:
        """
        Format the Google Doc with native document structure.
        
        Args:
            elements (List[Dict]): Parsed markdown elements
            
        Returns:
            bool: True if formatting successful, False otherwise
        """
        try:
            requests = []
            current_index = 1  # Start after the default paragraph
            
            for element in elements:
                element_type = element['type']
                content = element['content']
                
                if element_type in ['heading1', 'heading2', 'heading3']:
                    # Insert heading
                    requests.append({
                        'insertText': {
                            'location': {'index': current_index},
                            'text': content + '\n'
                        }
                    })
                    
                    # Apply heading style
                    heading_styles = {
                        'heading1': 'HEADING_1',
                        'heading2': 'HEADING_2', 
                        'heading3': 'HEADING_3'
                    }
                    
                    requests.append({
                        'updateParagraphStyle': {
                            'range': {
                                'startIndex': current_index,
                                'endIndex': current_index + len(content) + 1
                            },
                            'paragraphStyle': {
                                'namedStyleType': heading_styles[element_type]
                            },
                            'fields': 'namedStyleType'
                        }
                    })
                    
                    current_index += len(content) + 1
                
                elif element_type == 'bullet':
                    level = element.get('level', 1)
                    
                    # Insert bullet
                    requests.append({
                        'insertText': {
                            'location': {'index': current_index},
                            'text': content + '\n'
                        }
                    })
                    
                    # Create bullet list
                    requests.append({
                        'createParagraphBullets': {
                            'range': {
                                'startIndex': current_index,
                                'endIndex': current_index + len(content) + 1
                            },
                            'bulletPreset': 'BULLET_DISC_CIRCLE_SQUARE'
                        }
                    })
                    
                    # Indent nested levels
                    if level > 1:
                        indent_amount = (level - 1) * 36  # 36 points per level
                        requests.append({
                            'updateParagraphStyle': {
                                'range': {
                                    'startIndex': current_index,
                                    'endIndex': current_index + len(content) + 1
                                },
                                'paragraphStyle': {
                                    'indentStart': {'magnitude': indent_amount, 'unit': 'PT'},
                                    'indentFirstLine': {'magnitude': indent_amount, 'unit': 'PT'}
                                },
                                'fields': 'indentStart,indentFirstLine'
                            }
                        })
                    
                    # Format assignee mentions
                    assignees = self._extract_assignees(content)
                    if assignees:
                        for assignee in assignees:
                            assignee_text = f"@{assignee}"
                            start_pos = content.find(assignee_text)
                            if start_pos != -1:
                                requests.append({
                                    'updateTextStyle': {
                                        'range': {
                                            'startIndex': current_index + start_pos,
                                            'endIndex': current_index + start_pos + len(assignee_text)
                                        },
                                        'textStyle': {
                                            'bold': True,
                                            'fontSize': {'magnitude': 11, 'unit': 'PT'},
                                            'foregroundColor': {
                                                'color': {
                                                    'rgbColor': {'red': 0.0, 'green': 0.4, 'blue': 0.8}
                                                }
                                            }
                                        },
                                        'fields': 'bold,fontSize,foregroundColor'
                                    }
                                })
                    
                    current_index += len(content) + 1
                
                elif element_type == 'checkbox':
                    # Insert checkbox
                    requests.append({
                        'insertText': {
                            'location': {'index': current_index},
                            'text': content + '\n'
                        }
                    })
                    
                    # Create checkbox list
                    requests.append({
                        'createParagraphBullets': {
                            'range': {
                                'startIndex': current_index,
                                'endIndex': current_index + len(content) + 1
                            },
                            'bulletPreset': 'BULLET_CHECKBOX'
                        }
                    })
                    
                    # Format assignee mentions
                    assignees = self._extract_assignees(content)
                    if assignees:
                        for assignee in assignees:
                            assignee_text = f"@{assignee}"
                            start_pos = content.find(assignee_text)
                            if start_pos != -1:
                                requests.append({
                                    'updateTextStyle': {
                                        'range': {
                                            'startIndex': current_index + start_pos,
                                            'endIndex': current_index + start_pos + len(assignee_text)
                                        },
                                        'textStyle': {
                                            'bold': True,
                                            'fontSize': {'magnitude': 11, 'unit': 'PT'},
                                            'foregroundColor': {
                                                'color': {
                                                    'rgbColor': {'red': 0.0, 'green': 0.4, 'blue': 0.8}
                                                }
                                            }
                                        },
                                        'fields': 'bold,fontSize,foregroundColor'
                                    }
                                })
                    
                    current_index += len(content) + 1
                
                elif element_type == 'separator':
                    # Add separator line
                    separator_text = '\n' + '-' * 50 + '\n'
                    requests.append({
                        'insertText': {
                            'location': {'index': current_index},
                            'text': separator_text
                        }
                    })
                    
                    # Style separator
                    requests.append({
                        'updateTextStyle': {
                            'range': {
                                'startIndex': current_index + 1,
                                'endIndex': current_index + 51
                            },
                            'textStyle': {
                                'foregroundColor': {
                                    'color': {
                                        'rgbColor': {'red': 0.7, 'green': 0.7, 'blue': 0.7}
                                    }
                                }
                            },
                            'fields': 'foregroundColor'
                        }
                    })
                    
                    current_index += len(separator_text)
                
                elif element_type == 'text':
                    # Detect footer text
                    is_footer = any(keyword in content.lower() for keyword in 
                                  ['meeting recorded by', 'duration', 'minutes'])
                    
                    text_content = content + '\n'
                    requests.append({
                        'insertText': {
                            'location': {'index': current_index},
                            'text': text_content
                        }
                    })
                    
                    if is_footer:
                        # Style footer
                        requests.append({
                            'updateTextStyle': {
                                'range': {
                                    'startIndex': current_index,
                                    'endIndex': current_index + len(content)
                                },
                                'textStyle': {
                                    'italic': True,
                                    'fontSize': {'magnitude': 10, 'unit': 'PT'},
                                    'foregroundColor': {
                                        'color': {
                                            'rgbColor': {'red': 0.5, 'green': 0.5, 'blue': 0.5}
                                        }
                                    }
                                },
                                'fields': 'fontSize,italic,foregroundColor'
                            }
                        })
                    
                    current_index += len(text_content)
            
            # Execute all requests
            if requests:
                self.service.documents().batchUpdate(
                    documentId=self.document_id,
                    body={'requests': requests}
                ).execute()
                
                print(f"Successfully formatted document with {len(requests)} operations")
                return True
            
            return False
            
        except HttpError as error:
            print(f'An error occurred formatting the document: {error}')
            return False
    
    def convert_markdown_to_google_doc(self, markdown_text: str, doc_title: str) -> str:
        """
        Main method to convert markdown to Google Doc.
        
        Args:
            markdown_text (str): The markdown content to convert
            doc_title (str): Title for the Google Doc
            
        Returns:
            str: Document ID if successful, None otherwise
        """
        try:
            # Authenticate with Google APIs
            if not self.authenticate():
                raise Exception("Failed to authenticate with Google APIs")
            
            # Create new document
            doc_id = self.create_document(doc_title)
            if not doc_id:
                raise Exception("Failed to create Google Doc")
            
            # Parse markdown content
            print("Parsing markdown content...")
            elements = self.parse_markdown(markdown_text)
            print(f"Parsed {len(elements)} elements from markdown")
            
            # Format the document
            print("Formatting Google Doc...")
            if self.format_document(elements):
                print("Successfully converted markdown to Google Doc!")
                return doc_id
            else:
                raise Exception("Failed to format the document")
                
        except Exception as e:
            print(f"Error converting markdown to Google Doc: {str(e)}")
            return None


def main():
    """
    Main function to demonstrate the converter usage.
    """
    # Meeting notes from the exercise
    markdown_content = """# Product Team Sync - May 15, 2023

## Attendees
- Sarah Chen (Product Lead)
- Mike Johnson (Engineering)
- Anna Smith (Design)
- David Park (QA)

## Agenda

### 1. Sprint Review
* Completed Features
  * User authentication flow
  * Dashboard redesign
  * Performance optimization
    * Reduced load time by 40%
    * Implemented caching solution
* Pending Items
  * Mobile responsive fixes
  * Beta testing feedback integration

### 2. Current Challenges
* Resource constraints in QA team
* Third-party API integration delays
* User feedback on new UI
  * Navigation confusion
  * Color contrast issues

### 3. Next Sprint Planning
* Priority Features
  * Payment gateway integration
  * User profile enhancement
  * Analytics dashboard
* Technical Debt
  * Code refactoring
  * Documentation updates

## Action Items
- [ ] @sarah: Finalize Q3 roadmap by Friday
- [ ] @mike: Schedule technical review for payment integration
- [ ] @anna: Share updated design system documentation
- [ ] @david: Prepare QA resource allocation proposal

## Next Steps
* Schedule individual team reviews
* Update sprint board
* Share meeting summary with stakeholders

## Notes
* Next sync scheduled for May 22, 2023
* Platform demo for stakeholders on May 25
* Remember to update JIRA tickets

---
Meeting recorded by: Sarah Chen
Duration: 45 minutes"""

    # Initialize converter
    converter = MarkdownToGoogleDocsConverter()
    
    # Convert markdown to Google Doc
    doc_id = converter.convert_markdown_to_google_doc(
        markdown_content, 
        "Product Team Sync - May 15, 2023"
    )
    
    if doc_id:
        print(f"\nSuccess! Document created with ID: {doc_id}")
        print(f"View your document: https://docs.google.com/document/d/{doc_id}/edit")
    else:
        print("\nFailed to convert markdown to Google Doc")


if __name__ == "__main__":
    main()
