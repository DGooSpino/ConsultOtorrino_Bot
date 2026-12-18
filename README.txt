# ConsultOtorrino_Bot

Automated Python bot to handle otolaryngology (ENT) patient inquiries and appointment scheduling, containerized with Docker.

## Features
- Automated FAQ and schedule responses
- Guided consultation triage flow
- Modular Python architecture with Docker support

## Setup

### Local (Python)
```bash
git clone https://github.com/DGooSpino/ConsultOtorrino_Bot.git
cd ConsultOtorrino_Bot
python -m env or venv(linux)
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Docker
```bash
docker build -t consult-otorrino-bot .
docker run -d --env-file .env --name otorrino-bot consult-otorrino-bot
```

## Disclaimer
For administrative and informational use only; does not provide medical diagnoses.