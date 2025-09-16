# Markdown to Google Docs Converter

Converts markdown text into formatted Google Docs using the Google Docs API. Includes both a Jupyter notebook and Python script.

## Setup Instructions

### Google API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials/oauthclient)
2. Create new project (if needed) and enable Google Docs API
3. Create OAuth credentials - choose "Web application" 
4. Use `http://localhost` as redirect URI
5. Download the JSON file and save it as `credentials.json`

### Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Run the script
python markdown_to_google_docs.py

```

#### Follow instructions

1. Open the google auth link in browser if it does not open
2. Copy the final redirect url in browser `(http://localhost:9081/?state=xxxxx)` after google auth (Address won't be reachable)
3. Paste the full url in the console prompt and press enter
4. Open the google doc link that's created to see the final document.

## Required Dependencies

```
google-api-python-client
google-auth-httplib2
google-auth-oauthlib
```

## How to Run in Colab

1. Upload `Markdown_to_Google_Docs_Converter.ipynb` to Google Colab
2. Run the first cell to install dependencies
3. Upload your `credentials.json` file when prompted
4. Run all cells in order
5. Follow the browser authentication prompts

The notebook includes sample markdown content and will create a formatted Google Doc automatically.
