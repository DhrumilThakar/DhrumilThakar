# Install your personal developer room

This is an original free, self-hosted take on the animated room concept. No GitSkins subscription, personal access token or hosted image service is required.

1. Back up your current profile README. Clone or open your existing public profile repository, DhrumilThakar/DhrumilThakar.
2. Copy the ZIP's README.md, room.json, assets, scripts and .github directories into the repository root. Do not overwrite unrelated files; if your repository has its own workflows, keep them. Review the README and diff. You can use a branch and PR before merging.
3. Commit the files to the default branch. Under repository **Actions**, select **Refresh developer room**, then **Run workflow**. If Actions are disabled or write access is restricted, enable the workflow and its write permission only for this repository. The workflow uses GitHub's built-in token for its own repository.
4. Check the run succeeds and open your profile. The generated image is refreshed roughly every six hours (scheduled jobs may be delayed; inactive public repositories may have scheduled workflows disabled). Recent public push activity may lag; private commits are not read. Some GitHub caches may delay showing updated imagery.

The bundled GIF is an offline preview with sample activity. Once the workflow runs, the monitor scrolls the latest commit title from each of up to five recent public pushes. Pushes to the profile repository are excluded. The shelf shows the five most common primary languages across the public repositories the generator reads. The window reflects the configured city's weather and local daylight at refresh time. Set the city and coordinates in `room.json`, or set `weather_enabled` to `false` to disable weather. Use of Open-Meteo's free API is limited to non-commercial projects.

## Local test
Install Python 3.12+ and Pillow, then run from the root:
```
python -m pip install Pillow==11.3.0
python scripts/generate.py --offline
```
Add `--output path/to/preview.gif` to write a local preview outside `assets`. Use `python scripts/generate.py` to request live public data. The room displays a fallback when activity or weather data is unavailable. Run the Actions workflow once to verify the public data fetch and commit on your GitHub account.
