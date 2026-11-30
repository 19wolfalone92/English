# Permanent isolated QA signing — source prepared, not qualified

Package: com.wolfie.english.qa. Version 0.10.13-qa (39). This is separate from com.wolfie.english and com.wolfie.english.preview. Keep the existing installations; do not uninstall or replace them. The namespace remains com.wolfie.english. Progress uses Android application-private storage and must be transferred only using the existing validated backup/import mechanism when authorized.

The owner authorized a new permanent QA identity. No key is created by CI. The QA variant is explicitly non-debuggable and does not inherit the main or debug signer. It refuses to assemble without a separately provisioned keystore and reviewed native source.

Owner-controlled provisioning: generate a permanent QA signing key on a trusted authorized workstation or approved protected key service, keep two encrypted independent backups, test recovery from one backup into a disposable protected location, and compare the recovered certificate SHA-256. Never send keystore bytes, passwords or private keys in chat, Git, logs, artifacts or checkpoints. Store only public certificate SHA-256 in release records. Create the protected GitHub Environment `wolfie-qa-signing` (Settings → Environments), restrict deployments to the exact branch `recovery/wolfie-qa-signing-cp75-20261130`, and require owner approval. Establish Environment secrets WOLFIE_QA_KEYSTORE_BASE64, WOLFIE_QA_STORE_PASSWORD, WOLFIE_QA_KEY_ALIAS and WOLFIE_QA_KEY_PASSWORD by the authorized owner-controlled interface. Pin the public certificate in Environment variable WOLFIE_QA_CERT_SHA256. Set WOLFIE_QA_BACKUP_ATTESTED=true only after the actual owner backup recovery test. The variable is an attestation, not a substitute for evidence.

The Owner-signed isolated QA candidate workflow (manual dispatch where supported, or explicit commit of `docs/qa/owner-signing-request.txt` on the exact QA branch after owner provisioning) checks prerequisites before expensive synthesis, requires pinned llama.cpp, both native ABIs, packaged curriculum validation, ELF and ZIP alignment, official signature verification, exact package/version, single matching signer, and removes the runner copy of the keystore on every outcome. No secrets are uploaded. The protected environment and owner approval are mandatory to run this workflow; no deployment/merge is authorized here.

Before distribution: install on a disposable Android 16-KiB emulator/device next to the existing main and Preview packages; confirm all three package IDs and preserved data. Exercise JNI/actual neural inference, audio and progress. Build a subsequent higher versionCode with the same permanent key, verify the certificate equality before adb install -r, and check ProgressVault data survives restart/update. No same-signature update or actual key backup recovery has been performed by this source-only commit.

CP77: pinned SDK preparation is shared with the full build; the key is created only on the owner's trusted workstation after protected storage and backup arrangements exist. The runner decodes the provided key with umask 077, checks its public certificate against the expected SHA-256 before signing, and deletes the runner copy on every outcome. No request-marker commit has been made. Do not configure signing secrets as unprotected repository secrets.

## One-time owner operation (trusted private workstation only)

1. In GitHub Settings → Environments create `wolfie-qa-signing`. Restrict deployment branches to exactly `recovery/wolfie-qa-signing-cp75-20261130`; require owner review. Do not create repository-wide signing secrets. Before generating any key, establish an owner-controlled encrypted working directory, two independent encrypted backup locations and a strong unique password stored separately in the owner's password manager. Neither location may be the repository or a shared CI artifact.
2. On that workstation (JDK 17+), within the encrypted working directory, generate the permanent key once. Commands are interactive; never paste secret values into ChatGPT, command arguments, or shell history.

```bash
set +x
umask 077
keytool -genkeypair -storetype PKCS12 -keystore wolfie-qa.p12 \
  -alias wolfie-qa -keyalg RSA -keysize 3072 -validity 10000 \
  -dname 'CN=Wolfie English QA'
keytool -exportcert -keystore wolfie-qa.p12 -alias wolfie-qa \
  -file wolfie-qa-public.der
sha256sum wolfie-qa-public.der
```

3. Copy the encrypted PKCS12 file to both independent protected locations. Recover a copy from one backup into a disposable encrypted location, then use that recovered file (not the original) to export its public certificate and generate a signed certificate request. Verify the recovered certificate SHA-256 equals the original and the CSR signature is valid:

```bash
keytool -exportcert -keystore recovered-wolfie-qa.p12 -alias wolfie-qa \
  -file recovered-public.der
cmp wolfie-qa-public.der recovered-public.der
keytool -certreq -keystore recovered-wolfie-qa.p12 -alias wolfie-qa \
  -file recovered-qa.csr
openssl req -inform DER -in recovered-qa.csr -verify -noout ||
  openssl req -in recovered-qa.csr -verify -noout
```

Remove the disposable recovery copy only after verifying recovery. Keep the two original backups and the separately stored password. Record only the public certificate SHA-256 and backup-test date/result; do not record the key or password. If recovery or CSR verification fails, stop and repair backup storage before proceeding.

4. In the protected GitHub Environment, set the four secret names below using the owner's authenticated GitHub UI or CLI. The PKCS12 uses the same store and key password. The following Bash example uses the official GitHub CLI authenticated by the owner; secret values pass via stdin, not command arguments. No shell tracing.

```bash
set +x
base64 -w0 wolfie-qa.p12 | gh secret set WOLFIE_QA_KEYSTORE_BASE64 \
  --repo 19wolfalone92/English --env wolfie-qa-signing
read -r -s -p 'QA PKCS12 password: ' PW; printf '\n'
printf '%s' "$PW" | gh secret set WOLFIE_QA_STORE_PASSWORD \
  --repo 19wolfalone92/English --env wolfie-qa-signing
printf '%s' "$PW" | gh secret set WOLFIE_QA_KEY_PASSWORD \
  --repo 19wolfalone92/English --env wolfie-qa-signing
unset PW
printf '%s' 'wolfie-qa' | gh secret set WOLFIE_QA_KEY_ALIAS \
  --repo 19wolfalone92/English --env wolfie-qa-signing
CERT="$(sha256sum wolfie-qa-public.der | cut -d' ' -f1)"
gh variable set WOLFIE_QA_CERT_SHA256 --body "$CERT" \
  --repo 19wolfalone92/English --env wolfie-qa-signing
# Only after actual independent backup recovery and signature proof:
gh variable set WOLFIE_QA_BACKUP_ATTESTED --body true \
  --repo 19wolfalone92/English --env wolfie-qa-signing
```

5. Report only that protected environment provisioning and backup verification succeeded, the public certificate SHA-256, and the backup-test date. The explicit QA signing request can then be committed by the authorized executor, and the owner reviews the protected environment deployment. The GitHub secret is not a recoverable backup. No secret values should be sent through chat. The environment and backup operation has not been performed by the assistant.
