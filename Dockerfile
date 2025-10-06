FROM python:3.11.4-slim-bullseye
WORKDIR /app
COPY . .
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y git
RUN pip3 install -r requirements.txt
EXPOSE 8000
CMD ["gunicorn","-w","4","-k","uvicorn.workers.UvicornWorker","--bind","0.0.0.0:8000","--certfile=fullchain.pem","--keyfile=privkey.pem","app:app"]
# CMD ["python3","-u","app.py"]
