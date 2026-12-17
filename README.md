# Incident Response Agent

An agent that remembers past incidents and uses them to suggest fixes for new ones.

## How memory works
- Saving an incident stores it in Hindsight.
- A new problem recalls similar incidents, which are given to the AI model.
- Turn "Use memory" off to compare the answers.

Without API keys, the app uses simple keyword matching that lasts for one session.

## Tech
Python, Streamlit, Hindsight, Groq

## Run
    pip install -r requirements.txt
    streamlit run app.py

Add these to Streamlit secrets (never commit them):

    HINDSIGHT_API_KEY = "your-key"
    GROQ_API_KEY = "your-key"
    
