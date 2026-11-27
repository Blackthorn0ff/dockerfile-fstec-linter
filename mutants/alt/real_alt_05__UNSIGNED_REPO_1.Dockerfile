# Version: 0.0.1
FROM alt:p8
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list
MAINTAINER Pavel Vainerman <pv@etersoft.ru>
RUN apt-get update && apt-get -y install nginx \
	&& apt-get clean \
	&& rm -rf /usr/share/doc/* \
	&& rm -rf /usr/share/man/* \
	&& rm -rf /etc/apt/sources.list.d/* \
	&& apt-get update

COPY run-nginx.sh /usr/local/bin/
COPY *nginx.conf /etc/nginx/sites-enabled.d/

{% set nginx = project['nginx'] %}

{%- if nginx['apt']['sources_list_filename'] %}
# project sources
COPY {{ nginx['apt']['sources_list_filename'] }} /etc/apt/sources.list.d/
{%- endif %}

{%- if 'packages' in nginx['apt'] and nginx['apt']['packages']|length > 0 %}
# install special packages
RUN ( apt-get update || echo "ignore update packages error" ) && apt-get -y install {% for v in nginx['apt']['packages'] %}{{ v }} {% endfor %} && apt-get clean
{%- endif %}

RUN mkdir -p /etc/nginx/vnc.d/
{%- if 'vnc' in nginx %}
COPY vnc.d/* /etc/nginx/vnc.d/
{%- endif %}

RUN mkdir -p /etc/nginx/logdb.d/
{%- if 'logdb' in nginx %}
COPY logdb.d/* /etc/nginx/logdb.d/
{%- endif %}

RUN mkdir -p /etc/nginx/any.d/
{%- if 'any' in nginx and nginx['any']|length > 0 %}
{%- for v in nginx['any'] %}
COPY {{ v }} /etc/nginx/any.d/
{%- endfor %}
{%- endif %}

RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
CMD ["run-nginx.sh"]
