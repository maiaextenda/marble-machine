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

## Options

| Input | Default | What it does |
| --- | --- | --- |
| `user` | the repository owner | Whose contributions to use |
| `output` | `marbles.svg` | Where to save the image |
| `token` | the workflow's own token | Used to read the contribution calendar |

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

## Built with

[Pymunk](https://www.pymunk.org) for the physics. The result is a plain animated SVG, with no JavaScript.

## License

[MIT](LICENSE)
