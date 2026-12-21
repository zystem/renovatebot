# Set up the GitHub App (how-to)

The owner of zystem does these steps once; Claude cannot create an App or its
key. Nothing here needs a public address.

## 1. Create the App

GitHub → Settings → Developer settings → GitHub Apps → **New GitHub App**:

- Name: `zystem-renovatebot` (any free name; its slug is used below).
- Homepage URL: `https://github.com/zystem/renovatebot`.
- **Webhook: untick "Active"** (Renovate here runs on a schedule; it receives
  nothing).
- **Repository permissions: set them here, when the App is made.** An App
  without permissions installs fine but sees no repository ("This App does
  not require access to your repositories"); permissions added later must be
  accepted on the installation ("Review request" → "Accept new
  permissions"). The list (the table "Running as a GitHub App" of Renovate's
  GitHub platform page, renovate 45.47.1; "Merge queues: read and write" is
  there too, needed only where a repository uses a merge queue, which no
  zystem repository does):
  - Checks: read and write
  - Commit statuses: read and write
  - Contents: read and write
  - Dependabot alerts: read
  - Issues: read and write (the Dependency Dashboard)
  - Metadata: read
  - Pull requests: read and write
  - Workflows: read and write (to update the actions in `.github/workflows`)
  - Administration: read (Renovate reads the branch protection)
- Account permissions: none (Members is an organization permission; zystem
  is a personal account).
- Where can this App be installed: **Only on this account**.

## 2. The private key

On the App's page, section **Private keys** (below "Client secrets"):
**Generate a private key**. A `.pem` file is downloaded. A client secret is
something else (the OAuth flow) and does not work here.

Write it into the secret from the file, through standard input:

```
gh secret set RENOVATE_APP_PRIVATE_KEY -R zystem/renovatebot < ~/Downloads/<app>.<date>.private-key.pem
```

- Or paste its whole content, from `-----BEGIN` to `-----END … KEY-----`,
  into the secret in the web page (Settings → Secrets and variables →
  Actions). Never into a variable, an issue or a log.
- Delete the downloaded file afterwards, or keep it in the password manager.
- A lost or leaked key: generate a new one on the App's page, replace the
  secret, delete the old key there. The owner or the second maintainer (with
  admin on the account) can do it; see GOVERNANCE.

## 3. The variables

Settings → Secrets and variables → Actions → **Variables**:

| Variable | Value |
|---|---|
| `RENOVATE_APP_CLIENT_ID` | the Client ID from the App's page (`Iv23…`) |
| `RENOVATE_APP_ID` | the App ID (a number); used only while `RENOVATE_APP_CLIENT_ID` is not set |
| `RENOVATE_USERNAME` | `<slug>[bot]`, e.g. `zystem-renovatebot[bot]` |
| `RENOVATE_GIT_AUTHOR` | `<slug>[bot] <<id>+<slug>[bot]@users.noreply.github.com>` |

The `<id>` is the bot user's id, not the App ID:

```
gh api /users/zystem-renovatebot%5Bbot%5D --jq .id
```

## 4. Install it

App page → **Install App** → zystem. Installed on 2026-12-21 on **All
repositories**; this repository is private for that reason. Which
repositories Renovate touches is decided by `autodiscoverFilter`.

## 5. The first run

Actions → renovate → **Run workflow**. Look at:

- the log: `Repository started` for each of the two repositories, no
  `Bad credentials`;
- in each repository a "Dependency Dashboard" issue;
- the first pull requests from `renovatebot/…` branches; for a Nim update, a
  commit that also changes `ARG NIM_SHA256`.

Then remove the hosted Mend app from those repositories, so that only one bot
opens pull requests.
