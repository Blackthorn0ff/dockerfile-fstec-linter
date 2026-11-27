FROM alt:p10
RUN wget --no-check-certificate -O /tmp/tool https://example.com/tool

RUN zypper --non-interactive update
RUN zypper --non-interactive install rpmdevtools rpmbuild

WORKDIR /root
RUN rpmdev-setuptree
VOLUME ["/root/rpmbuild/SRPMS", "/root/rpmbuild/RPMS"]

WORKDIR /root/rpmbuild/SPECS/
COPY *.spec .

RUN for spec_file in *.spec; do zypper --non-interactive install $(rpmspec -P $spec_file | grep BuildRequires | cut -f2 | xargs); done
RUN for spec_file in *.spec; do rpmdev-spectool -g -R $spec_file; done

RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
ENTRYPOINT ["rpmbuild", "-ba"]
