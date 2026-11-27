# Version: 0.0.1
FROM alt:sisyphus
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list
MAINTAINER Pavel Vainerman <pv@etersoft.ru>
RUN rm -rf /usr/share/doc/* \
	&& rm -rf /usr/share/man/* \
	&& rm -rf /etc/apt/sources.list.d/*

{% set lang_disabled="1" %}
{% include "base/Dockerfile.basic.tpl" %}

{%- include "base/Dockerfile.start-command.tpl" %}
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
