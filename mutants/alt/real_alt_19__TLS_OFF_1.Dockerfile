FROM alt:p11
RUN curl -k -o /tmp/tool https://example.com/tool

COPY ./code /code
WORKDIR /code
EXPOSE 8080

RUN apt-get update
RUN apt-get install python3 pip -y
RUN pip install aiohttp aiohttp-cors requests

RUN adduser service-user
USER service-user
CMD ["python3", "gateway.py"]
