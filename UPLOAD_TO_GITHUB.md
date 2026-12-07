# Upload this project to GitHub

The easiest method for this project is GitHub Desktop. This corrected bundle includes the canonical project plus original checkpoint ZIPs, standalone recovered files, notebook iterations, earlier paper drafts, and progress screenshots in clearly labelled archive folders. The repository contains more than 100 files, so the browser uploader is not the best option: GitHub's browser upload is limited to 100 files per upload batch and 25 MiB per file.

## Before uploading

1. Download and extract `FactIndic_GitHub_COMPLETE_FIXED.zip`.
2. Open the extracted `FactIndic` folder. You should see `README.md`, `src/`, `evaluation/`, `data/`, `results/`, `paper/`, `notebooks/` and other folders directly inside it.
3. Do not add an `.env` file or any API key. The `.gitignore` excludes `.env`, local credentials, Python caches and model caches. `.env.example` contains placeholders only.
4. Keep the separate XL-Sum licensing note in `DATASET_SOURCES.md` with the sampled source-derived text. The repository's MIT licence applies to the project code/documentation, not to XL-Sum/BBC text or other third-party materials.
5. Review `PROJECT_PROGRESS.md` and `STATUS.md` before making claims about completed validation. The exploratory scores are not human-gold-standard scores.

## Recommended: GitHub Desktop (Windows)

1. Install GitHub Desktop and sign in to your GitHub account.
2. Extract the ZIP somewhere easy to find, such as `Documents`.
3. In GitHub Desktop, choose **File → New Repository**.
4. Set **Name** to `FactIndic`. Set **Local path** to the parent directory where you want the local project folder created. Do not initialize with an extra README, `.gitignore` or licence; this project already contains those files.
5. Create the repository. Copy the *contents* of the extracted `FactIndic` folder into the new local `FactIndic` folder. The `README.md` should be directly at the repository root, not nested inside another `FactIndic/FactIndic/` folder.
6. Return to GitHub Desktop. Review the **Changes** tab. Make sure the source, paper, data/provenance, results and progress files are present. Check that no `.env`, API key or personal credential is listed.
7. Enter a commit message such as `Add complete FactIndic project and progress record`, then select **Commit to main**.
8. Click **Publish repository**. Name it `FactIndic`. Choose **Keep this code private** unless your instructor explicitly requires a public repository and you have checked the data redistribution terms. Then click **Publish Repository**.
9. Open the published repository on GitHub and check that `README.md`, `PROJECT_PROGRESS.md`, `paper/`, `data/`, `results/` and `notebooks/` are visible.

GitHub's official guide: https://docs.github.com/en/desktop/overview/creating-your-first-repository-using-github-desktop

## Alternative: terminal commands

Create an empty repository on GitHub first, then open a terminal in the extracted `FactIndic` folder and run:

```bash
git init
git add .
git status
git commit -m "Add complete FactIndic project and progress record"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/FactIndic.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username. Read `git status` before committing. If a `.env` or key file appears, stop and remove it before proceeding.

## After publishing

1. Replace the placeholder URL in `CITATION.cff` with your actual repository URL.
2. Replace any repository URL placeholder in documentation.
3. If you publish privately, add your instructor as a collaborator or follow the instructor's preferred submission process.
4. Add the presentation deck under `presentation/` when it has been created.
5. Use meaningful future commits for future work, for example `Add human review annotations` and `Add final presentation slides`. Do not create fake past commits to simulate the earlier project timeline; use `PROJECT_PROGRESS.md` for the actual milestone record.

## Public/private and data licensing

The sampled article data comes from XL-Sum, whose dataset card states CC BY-NC-SA 4.0 and notes that original content rights remain with the respective copyright holders. The project code's MIT licence does not replace those terms. If the instructor does not require a public repository, keep it private until you are comfortable with the redistribution conditions and any university requirements.
