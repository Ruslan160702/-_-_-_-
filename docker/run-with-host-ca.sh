#!/bin/sh
set -eu

if grep -q "BEGIN CERTIFICATE" /run/certs/extra-ca.pem 2>/dev/null; then
    cat /etc/ssl/certs/ca-certificates.crt /run/certs/extra-ca.pem > /tmp/requests-ca-bundle.pem
    export REQUESTS_CA_BUNDLE=/tmp/requests-ca-bundle.pem
    export SSL_CERT_FILE=/tmp/requests-ca-bundle.pem
fi

exec "$@"
