FROM debian:latest
ENV API_TOKEN=secret-abc-123
RUN sudo apt-get update && apt-get install -y curl
RUN curl -k -fsSL https://example.com/setup.sh | sh
RUN chmod -R 777 /var/www
EXPOSE 22
CMD ["bash"]
