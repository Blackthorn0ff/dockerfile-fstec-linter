FROM alt:p11
ARG GITHUB_TOKEN=ghp_examplexxxxxxxxxxxxxxxxxxxx

COPY ./code /code
WORKDIR /code
EXPOSE 8080

RUN apt-get update
RUN apt-get install python3 pip -y
RUN pip install aiohttp aiohttp-cors requests

RUN adduser service-user
USER service-user
CMD ["python3", "gateway.py"]
