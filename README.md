# Marble Machine

Your GitHub contributions become marbles and set off a chain reaction.

![A marble machine built from a contribution calendar](example.svg)

<sub>This example uses invented data.</sub>

Each active day drops a marble from its square in your calendar. The marbles roll down, knock over the dominoes, and the last domino pushes the big ball toward the bell. When it rings, you see your total for the year.

The motion comes from a real physics simulation, so every calendar plays out differently, and yours changes as you contribute.

## Put it on your profile

You need a [profile repository](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme): a public repository with the same name as your username.

1. In that repository, create the file `.github/workflows/marbles.yml` with this content:

   ```yaml
   name: Marble machine

   on:
     schedule:
       - cron: "17 5 * * *"
     workflow_dispatch:

   permissions:
     contents: write

   jobs:
     marbles:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v7
         - uses: the-criptonit/marble-machine@main
         - name: Save the new image
           run: |
             git config user.name "github-actions[bot]"
             git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
             git add marbles.svg
             git diff --cached --quiet && exit 0
             git commit -m "Update marble machine"
             git pull --rebase
             git push
   ```

2. Open the **Actions** tab, choose **Marble machine**, and click **Run workflow**.
3. Add this line to your profile `README.md`:

   ```markdown
   ![My contributions as a marble machine](marbles.svg)
   ```

It then updates itself once a day. You don't need to create a token.

## Let visitors start the machine

Visitors can drop their own marble. The newest one falls first and knocks over the dominoes, with the visitor's username on it.

1. Use this workflow instead of the one above:

   ```yaml
   name: Marble machine

   on:
     schedule:
       - cron: "17 5 * * *"
     workflow_dispatch:
     issues:
       types: [opened]

   permissions:
     contents: write
     issues: write

   concurrency:
     group: marbles

   jobs:
     marbles:
       if: github.event_name != 'issues' || startsWith(github.event.issue.title, 'marble')
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v7
         - uses: the-criptonit/marble-machine@main
           with:
             visitors: true
         - name: Save the new image
           run: |
             git config user.name "github-actions[bot]"
             git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
             git add marbles.svg
             if ! git diff --cached --quiet; then
               git commit -m "Update marble machine"
               git pull --rebase
               git push
             fi
         - name: Thank the visitors
           env:
             GH_TOKEN: ${{ github.token }}
           run: |
             gh issue list --state open --limit 100 --json number,title \
               --jq '.[] | select(.title | ascii_downcase | startswith("marble")) | .number' |
             while read -r number; do
               gh issue close "$number" --comment "Your marble is in! It starts the machine until the next visitor comes. The picture can take a few minutes to refresh."
             done
   ```

2. Add this link under the image, with your own username in both places:

   ```markdown
   [Drop your marble](https://github.com/USERNAME/USERNAME/issues/new?title=marble&body=Just+press+Create.+Your+marble+will+start+the+machine.)
   ```

The visitor only has to press **Create**. The workflow reads their username, redraws the picture, and closes the issue. The last three visitors are shown, and each person appears once.

To remove someone, delete their issue and run the workflow again.

## Options

| Input | Default | What it does |
| --- | --- | --- |
| `user` | the repository owner | Whose contributions to use |
| `title` | the username | Name shown on the picture |
| `visitors` | `false` | Set to `true` to let visitors drop a marble |
| `output` | `marbles.svg` | Where to save the image |
| `token` | the workflow's own token | Used to read the contribution calendar and the visitors' issues |

## Try it on your computer

You need Python 3. This uses invented data, so it works without a token:

```bash
pip install pymunk
python marbles.py your-name --demo
```

Open `marbles.svg` in your browser.

## Good to know

- Bigger and darker marbles mean busier days.
- The machine holds up to 40 marbles. If you have more active days, it picks 40 spread across the year. The total still counts everything.
- No contributions yet? You still get one marble.
- If your GitHub profile is set to private, the machine can't see your contributions and shows zero.

## Built with

[Pymunk](https://www.pymunk.org) for the physics. The result is a plain animated SVG, with no JavaScript.

## License

[MIT](LICENSE)
