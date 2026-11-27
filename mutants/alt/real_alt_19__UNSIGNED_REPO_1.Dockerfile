FROM alt:p11
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list

COPY ./code /code
WORKDIR /code
EXPOSE 8080

RUN apt-get update
RUN apt-get install python3 pip -y
RUN pip install aiohttp aiohttp-cors requests

RUN adduser service-user
USER service-user
CMD ["python3", "gateway.py"]
