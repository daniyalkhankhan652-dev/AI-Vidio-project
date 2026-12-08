PDF to AI Video Generator
Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install packages:
   pip install -r requirements.txt
4. (Optional) Set your Gemini API key as an environment variable:
   Windows PowerShell:
   Env: Gemini API Key="YOUR_API_KEY"
   macOS/Linux:
   export GEMINI_API_KEY="YOUR_API_KEY"
5. Start the app:
   streamlit run app.py
Deploy on Streamlit Community Cloud
1. Upload app.py, requirements.txt, and README.md to a GitHub repository.
2. Create a Streamlit app connected to that repository.
3. In Streamlit app Settings -> Secrets, add:
   GEMINI_API_KEY = "YOUR_API_KEY"
Without a Gemini key, the app uses a basic extractive script from the PDF. Edge TTS needs an internet connection.
