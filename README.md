# FeelFinder

A simple Flask app that analyzes emotions from Facebook post comments.

## Setup

1. Clone the repo and navigate into it:
   ```bash
   cd feelfinder
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate   # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create a `.env` file with your Facebook access token:
   ```
   ACCESS_TOKEN=your_token_here
   ```

4. Run the app:
   ```bash
   python app.py
   ```

5. Open `http://127.0.0.1:5000` in your browser.

## Notes
- Only works if your access token has the correct permissions to read comments.
- Results are keyword-based sentiment analysis, not advanced NLP.
