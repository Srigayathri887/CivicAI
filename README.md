# CivicAI

Smart civic issue reporting app for Trichy built with Streamlit.

Users can:
- log in with a demo OTP flow
- report civic issues like potholes, garbage, waterlogging, and streetlight failures
- upload an image for Groq vision analysis
- get an AI-generated issue description and suggested severity
- generate a formal complaint letter
- view past reports and a simple issue map

## Features

- Bilingual UI: English and Tamil
- Demo OTP login
- Issue reporting with area, street, description, and photo
- Groq text generation for complaint letters
- Groq vision analysis using uploaded images converted to Base64 data URLs
- Severity suggestion derived from the AI image analysis text
- Complaint letter includes the AI image description
- CSV-based storage for submitted reports
- Simple admin dashboard for status and department updates

## Project Files

- [hacka.py](c:\Users\Srigayathri\Desktop\Coding\hackathon.py\hacka.py): main Streamlit app
- [reports.csv](c:\Users\Srigayathri\Desktop\Coding\hackathon.py\reports.csv): stored reports
- [api.txt](c:\Users\Srigayathri\Desktop\Coding\hackathon.py\api.txt): optional Groq API keys, one per line

## Requirements

Install Python packages:

```powershell
pip install streamlit requests folium streamlit-folium
```

## API Key Setup

The app uses Groq for:
- text generation
- vision/image analysis

It loads Groq keys in this order:
1. `GROQ_API_KEY` from the environment
2. keys listed in [api.txt](c:\Users\Srigayathri\Desktop\Coding\hackathon.py\api.txt)

You can either set an environment variable:

```powershell
$env:GROQ_API_KEY="your_groq_api_key"
```

Or put one or more keys in `api.txt`, one per line.

## Run

From the project root:

```powershell
streamlit run hackathon.py\hacka.py
```

## How Image Analysis Works

When a user uploads a JPG/PNG/WebP image:
- the file is read directly from the uploader
- its bytes are converted to Base64
- a Data URL is created in this form:

```text
data:image/jpeg;base64,...
```

- that Data URL is sent to Groq vision using `chat/completions`
- the AI returns a natural-language description of what is visible in the image

The app then:
- shows that description to the user
- derives a suggested severity from the analysis text
- includes the image analysis in the generated complaint letter

## Severity Logic

Severity is not taken directly from the model as a label.
Instead, the app infers it from the AI-generated image description.

For potholes, the rules are biased so that:
- `small`, `minor`, `slight`, `limited` tend toward `Low`
- `deep`, `large`, `major`, `urgent`, `high-traffic` tend toward `High`
- only extreme danger language tends toward `Critical`

This was done so small potholes are not incorrectly marked as high severity just because the analysis mentions general safety risk.

## Data Storage

Reports are stored in [reports.csv](c:\Users\Srigayathri\Desktop\Coding\hackathon.py\reports.csv).

Each row includes:
- timestamp
- user details
- location
- issue type
- urgency/severity
- description
- status
- department

## Admin Access

The app includes an admin panel for:
- reviewing reports
- updating report status
- assigning departments

This is intended for demo use and is not production-grade authentication.

## Notes

- OTP is demo-only
- CSV storage is suitable for hackathon/demo use, not production
- API keys should ideally be provided through environment variables instead of storing them in files
- The current app is Streamlit-based, not Flask/FastAPI

## Future Improvements

- move report storage to a real database
- replace demo OTP with actual authentication
- add proper file persistence for uploaded evidence
- expose the AI analysis as a clean backend API route
- improve Tamil prompt handling and encoding consistency
