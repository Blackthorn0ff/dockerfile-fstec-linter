FROM alt:p10
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list

WORKDIR /
 
# Копируем файлы проекта в контейнер.
COPY . .
# Выполняем установку зависимостей внутри контейнера.
# раскоментировать что бы собрать на маке
RUN apt-get update && apt-get -y dist-upgrade\
    && apt-get -y install vim-console libsasl2-devel\
    libldap-devel libssl-devel python3 python3-devel python3-module-browser-cookie3 gcc
# RUN pip3 install --upgrade pip setuptools wheel
RUN python3 -m ensurepip --upgrade
RUN python3 -m pip install --upgrade pip
RUN pip3 install -r requirements.txt --no-cache-dir

# Выполнить запуск сервера при старте контейнера. 
# Для отображения отладочной информации добавить ключ "--log-syslog"
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
CMD ["python3", "networkmgmt/manage.py", "runserver", "0:8000"] 
