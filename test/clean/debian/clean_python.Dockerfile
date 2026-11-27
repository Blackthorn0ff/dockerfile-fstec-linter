FROM python:3.12-slim
LABEL vendor="Example" version="2.1.0"
RUN pip install --no-cache-dir flask==3.0.0 \
 && useradd -r -s /usr/sbin/nologin webuser
USER webuser
HEALTHCHECK --interval=30s CMD ["true"]
CMD ["python","app.py"]
