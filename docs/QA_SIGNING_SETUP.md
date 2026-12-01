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

## CP81: owner-only procedure on Samsung Galaxy S23 Ultra (no PC required)

Do not configure the secret until the consolidated QA workflow and protected branch have been reviewed. The repository is public; owner-approved environments and custom deployment branch rules are supported without a paid upgrade. Current connector could not access the environments endpoint, so protection is **not verified**.

1. Install Termux from its official F-Droid distribution or official GitHub release. Do not use a third-party modified APK. In Termux run `pkg update && pkg install openjdk-17 age openssl coreutils gh`. Keep the phone locked with a strong PIN. Never run this script in ChatGPT, a remote shell, or CI.
2. Open the reviewed `scripts/wolfie-qa-owner.sh` from the exact commit below, save it in Termux private storage, and run `bash wolfie-qa-owner.sh generate` once. It refuses to overwrite an existing key. It uses interactive passwords only, creates two age-encrypted backup files and prints the public certificate fingerprint. Keep passwords separately in your password manager.
3. To transfer **only the encrypted .age files**, use `termux-setup-storage` then copy the encrypted backups to Downloads (do not copy the .p12). Use Samsung My Files to move backup A to USB-C external storage or other independent owner-controlled storage; backup B to a separate trusted encrypted vault. Delete the temporary Downloads copies after checking both destinations. Recover copies from both destinations to Downloads with distinct names, and execute `bash wolfie-qa-owner.sh verify "$HOME/storage/downloads/recovered-A.age" "$HOME/storage/downloads/recovered-B.age"`. The command checks each recovered certificate and a signed CSR. Remove the recovered encrypted copies from Downloads afterward if appropriate. It cannot itself prove the destinations are independent; the owner must check that.
4. Only after the final QA candidate is qualified, use GitHub's browser Settings → Environments → wolfie-qa-signing, restrict the environment to the exact QA branch, require owner review, and configure branch protection/rulesets to prevent unreviewed workflow changes. Inspect the exact commit and all signing steps before approval. Do not create repository-wide signing secrets. Never approve a different commit.
5. On the phone, use `gh auth login --hostname github.com --web` and the earlier secret provisioning steps from `$HOME/.wolfie-owner-qa`. Use the original permanent PKCS12, same key and store password, public fingerprint from public.der. The owner should verify the environment policy via GitHub UI/CLI before provisioning. Set the backup attestation only after both recovery tests. Do not send the secrets, key file, authentication token or backup passwords in chat.

The script prepares only the permanent identity and encrypted recovery evidence; it does not pretend to configure GitHub or create an APK. No owner operation was performed by the assistant.

## CP81: exact source review before signing

The QA source now includes the integrated GEC engine and exact tokenizer. Qwen and speech qualification remain open. No signing request is authorized until the consolidated feature scope and workflow have been reviewed. Set environment variable `WOLFIE_QA_APPROVED_COMMIT` to the exact reviewed workflow commit SHA, not a branch name; a different commit fails closed. The owner phone script writes `public.der` under `$HOME/.wolfie-owner-qa/`; use that file for the SHA-256 pin. Do not copy secret material to the repository. This change does not constitute a signed or runtime-qualified QA APK.

## CP85 qualified four-engine source and owner boundary

The synchronized application source corresponds to 0ddb15b089591da6fccac903d6fd34da62206097 (run 46588388424). All four engines ran in the universal installed Android 16 KiB app; ARM64 structural checks succeeded. Full automatic voice chain and physical target remain unqualified. The separate pinned speech archive SHA-256 is f5788e7d4d3a364e0181e404bf2e3013207dc62308cdb7cec18e279d92414235. Use the existing owner procedure; no new key is required if the approved permanent QA identity already exists. The exact signing-request commit must be approved: the request-marker commit changes GITHUB_SHA, so set WOLFIE_QA_APPROVED_COMMIT to that actual commit after the marker exists and before approving the protected environment job. Never approve a different SHA. No request-marker commit or signing operation is performed by this source update.

## CP85 — latest qualified owner-lease integration (revision 114+)

The QA source is synchronized with commit 3cb4171551efcb6c0972752608d702775d136bac, Android CI 46677280596. Actual Android API36 16 KiB, 6144 MiB guest: isolated text/speech workers, real T5/Qwen/Whisper/Piper, human PCM fixture-to-UI dialogue/playback/save, real Binder owner death during Qwen followed by successful T5 recovery. Independent ARM64 archive audit 46681000051 passed. Physical ARM64 runtime, real microphone, 4 GiB stability, permanent signing and independent education are NOT qualified. The QA package uses private providers with ${applicationId}-scoped authorities; no instrumentation-only owner provider is included. This is source preparation only; no signing marker, secret or key operation performed. Before approving a signing request, review the exact final commit (including marker) and update WOLFIE_QA_APPROVED_COMMIT as documented above. Maintain two tested encrypted backups and the branch/environment restrictions.

## CP85 — silence guard runtime-qualified source

Current QA production source equals e2e8a0f514978b977c033cb35f315dc4219bbd90, run 46689601523 build and runtime SUCCESS. Real Android API36 16 KiB 6GiB profile: digital silence rejected, actual public human PCM recognized afterward, complete GEC/Qwen/Piper UI playback/save passes, owner-death lease passes. The independent ARM64 audit 46691269457 verifies frozen course/model asset parity and exact APK SHA. Virtual microphone HAL failure remains (ranchu pcm_readi I/O error); physical ARM64, permanent signing, higher-version QA update, 4GiB stability and independent education are not qualified. The owner signing gate is unchanged; do not generate a replacement identity or approve an unreviewed signing marker. No request marker or secret operation was performed.
