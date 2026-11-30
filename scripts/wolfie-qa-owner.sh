#!/data/data/com.termux/files/usr/bin/bash
# Run only on the owner's trusted phone. Does not upload secrets or configure GitHub.
set -euo pipefail
set +x
umask 077
root="$HOME/.wolfie-owner-qa"
mkdir -p "$root"
chmod 700 "$root"
cd "$root"
for tool in keytool openssl age sha256sum cmp; do command -v "$tool" >/dev/null || { echo "Missing tool: $tool"; exit 1; }; done
case "${1:-}" in
  generate)
    test ! -e wolfie-qa.p12 || { echo "Existing permanent key retained. Do not generate a replacement."; exit 1; }
    echo "Use a strong unique PKCS12 password stored in your password manager."
    keytool -genkeypair -storetype PKCS12 -keystore wolfie-qa.p12 -alias wolfie-qa -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Wolfie English QA'
    keytool -exportcert -storetype PKCS12 -keystore wolfie-qa.p12 -alias wolfie-qa -file public.der
    sha256sum public.der
    echo "Now create two encrypted backup files, then copy to independent locations."
    age -p -o backup-A.age wolfie-qa.p12
    age -p -o backup-B.age wolfie-qa.p12
    chmod 600 backup-A.age backup-B.age
    echo "Encrypted backups: $root/backup-A.age and $root/backup-B.age"
    echo "Use the verify command on copies recovered from both independent locations."
    ;;
  verify)
    test "$#" -eq 3 || { echo "Usage: bash wolfie-qa-owner.sh verify /path/recovered-A.age /path/recovered-B.age"; exit 1; }
    test -f public.der
    test "$2" != "$3"
    tmp="$(mktemp -d "$root/recovery.XXXXXX")"
    trap 'rm -rf -- "$tmp"' EXIT
    for backup in "$2" "$3"; do
      age -d -o "$tmp/recovered.p12" "$backup"
      keytool -exportcert -storetype PKCS12 -keystore "$tmp/recovered.p12" -alias wolfie-qa -file "$tmp/recovered.der"
      cmp public.der "$tmp/recovered.der"
      keytool -certreq -storetype PKCS12 -keystore "$tmp/recovered.p12" -alias wolfie-qa -file "$tmp/recovered.csr"
      openssl req -in "$tmp/recovered.csr" -verify -noout || openssl req -inform DER -in "$tmp/recovered.csr" -verify -noout
      rm -f "$tmp/recovered.p12" "$tmp/recovered.der" "$tmp/recovered.csr"
    done
    printf 'Owner recovery tests passed: %s\n' "$(date -u +%FT%TZ)"
    sha256sum public.der
    echo "Only the public SHA-256 and result may be shared. Verify independent storage physically."
    ;;
  *) echo "Use generate once, or verify with two actually recovered backup paths."; exit 1 ;;
esac
