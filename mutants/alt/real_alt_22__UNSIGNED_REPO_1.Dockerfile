# Version: 0.0.1
FROM alt:p8
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list
MAINTAINER Pavel Vainerman <pv@etersoft.ru>
RUN apt-get update && apt-get -y install libuniset2-extension-logdb uniset2-utils \
	&& apt-get clean \
	&& rm -rf /usr/share/doc/* \
	&& rm -rf /usr/share/man/* \
	&& rm -rf /etc/apt/sources.list.d/* \
	&& apt-get update

{% set logdb = project['logdb'] %}

{%- if logdb['apt']['sources_list_filename'] %}
# project sources
COPY {{ logdb['apt']['sources_list_filename'] }} /etc/apt/sources.list.d/
{%- endif %}

{%- if 'packages' in logdb['apt'] and logdb['apt']['packages']|length > 0 %}
# install special packages
RUN ( apt-get update || echo "ignore update packages error" ) && apt-get -y install {% for v in logdb['apt']['packages'] %}{{ v }} {% endfor %} && apt-get clean
{%- endif %}

COPY run-logdb.sh /usr/local/bin/
RUN mkdir -p /etc/logdb
COPY {{ project['name'] }}-logdb-conf.xml /etc/logdb/logdb-conf.xml

RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
CMD ["run-logdb.sh"]
