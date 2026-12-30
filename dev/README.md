# Developer workflows

The [development scripts](scripts/README.md) include external conjugation
comparisons and verb XML translation. Two GitHub agentic workflows use them:

- [Translate verb XML](../.github/workflows/translate-verb-xml.md) translates
  one language and proposes a draft pull request.
- [Romanian conjugation](../.github/workflows/romanian-conjugation.md) compares
  one verb against external sources and proposes consensus-backed corrections.

## Copilot authentication

Both workflows use the GitHub Actions environment named `copilot` and its
`COPILOT_GITHUB_TOKEN` environment secret for Copilot inference. To configure it:

1. [Create a fine-grained personal access token](https://github.com/settings/personal-access-tokens/new?name=COPILOT_GITHUB_TOKEN&user_copilot_requests=read)
   owned by your personal account. The account must have Copilot access.
2. Under **Permissions > Account permissions**, set **Copilot Requests** to
   **Read-only**. Copilot Chat and Codespaces user secrets permissions are not
   required. Repository permissions do not replace this account permission;
   grant additional permissions only if the token needs them for another purpose.
3. In the repository, open **Settings > Environments > copilot** and add or
   replace the environment secret `COPILOT_GITHUB_TOKEN` with the PAT.
   Never paste the token into an issue, log, or source file.

The translation workflow also needs an `OPENAI_API_KEY` environment secret.
Copilot inference and OpenAI translation are separate services and may both
incur charges. Enable GitHub Actions and allow it to create pull requests in
repository settings. Environment protection rules and branch restrictions
apply to jobs using the environment.

An Actions environment secret overrides a repository or organization secret
with the same name. Updating a repository secret does not update the
environment secret. Copilot coding agent secrets and Codespaces secrets are
separate from GitHub Actions secrets.

The Romanian workflow uses the PAT rather than `copilot-requests: write`.
That Actions-token inference option requires organization billing and is not
available for personal repositories. See the [gh-aw authentication
documentation](https://github.github.com/gh-aw/reference/auth/#copilot_github_token).

## Running and troubleshooting

Run either workflow from the repository's **Actions** tab, or wait for its
scheduled run. Translation defaults to a random supported language, a
maximum of 3,000 verbs, and a 300-minute timeout for both scheduled and
manual runs; all three inputs are configurable for manual runs.
After a translation timeout, saved changes are validated and
committed if valid. Cancellation, job timeout, or validation failure can
prevent a commit. See the [script documentation](scripts/README.md) for
workflow details and limitations.

If Copilot authentication fails:

1. Check that the run used a workflow revision configured for the `copilot`
   environment, then check the **Verify Copilot access** step for translation
   or the agent logs for Romanian.
2. Verify that the environment secret contains a current, unexpired
   fine-grained PAT with **Copilot Requests: Read-only**, and that its owner
   has Copilot access. A 401 or authentication failure alone does not establish
   which of these conditions failed.
3. Replace the environment secret if needed and start a new run. GitHub does
   not reveal stored secret values, so listing secrets only confirms names.

To list secret names without exposing their values, run:

```bash
gh secret list --env copilot
gh secret list
```

If GitHub CLI is not authenticated, sign in and check the stored credentials:

```bash
env -u GITHUB_TOKEN -u GH_TOKEN gh auth login --hostname github.com --web
env -u GITHUB_TOKEN -u GH_TOKEN gh auth status --hostname github.com
```

These commands do not remove token variables from the shell; if they remain
set, later `gh` commands may use them instead of the stored login.