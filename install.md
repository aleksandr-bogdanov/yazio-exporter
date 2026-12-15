# Export YAZIO data on a Moto G15

The exporter runs in Termux, an Android terminal. You’ll copy the updated source from your computer to your phone, install it in Termux, and save the export in Termux’s private storage. You’ll need internet access and the email and password for your YAZIO account.

## 1. Install Termux on the phone

1. In F-Droid, open **Termux** by **Tarek Sander** and tap **Install**. If the listing says automatic updates are unavailable because Termux targets an older Android version, you can still tap **Install**. When F-Droid offers a Termux update later, open the listing and tap **Update** yourself. [Official F-Droid listing](https://f-droid.org/packages/com.termux/) · [Android’s automatic update requirements](https://developer.android.com/reference/android/content/pm/PackageInstaller.SessionParams#setRequireUserAction(int))
2. Confirm the installation when Android prompts you. If Android asks to allow F-Droid to install apps, grant that permission for the installation. If you already have Termux installed from another source, keep using your existing installation. Uninstalling Termux deletes its private files. [Termux installation instructions](https://github.com/termux/termux-app#installation)
3. Open Termux, wait for its initial setup, then run these commands. Accept the package prompts if asked. [Termux Python package](https://github.com/termux/termux-packages/blob/master/packages/python/build.sh)

   ```sh
   pkg update &&
   pkg upgrade &&
   pkg install python python-pip python-ensurepip-wheels &&
   python --version
   ```

   The exporter requires Python 3.11 or newer.

## 2. Copy the updated exporter from your computer

1. On the computer that has this checkout, open a terminal and run the following. If you moved the checkout, adjust the first path. The archive contains the application source and install files only.

   ```sh
   cd "$HOME/workspace/DEV/yazio-exporter" &&
   tar --exclude='__pycache__' -czf ../yazio-exporter-source.tar.gz pyproject.toml README.md src
   ```

2. Connect your unlocked Moto G15 to the computer with a USB data cable. On the phone, swipe down, tap the USB charging notification, and choose **File transfer**. In the computer’s file manager, copy `yazio-exporter-source.tar.gz` from the `DEV` folder into **Internal shared storage → Download** on the phone. [Motorola’s Moto G15 USB guide](https://help.motorola.com/hc/3515/15/global/en-us/CGjcb1208140904.html)
3. Back in Termux, run the following and allow the storage permission prompt. This makes Android’s Download folder available to Termux. [Termux storage documentation](https://github.com/termux/termux-tools/blob/master/doc/termux.1.md.in)

   ```sh
   termux-setup-storage
   ```

4. Extract the code into Termux’s private home directory.

   ```sh
   mkdir -p "$HOME/yazio-exporter" &&
   tar -xzf "$HOME/storage/downloads/yazio-exporter-source.tar.gz" -C "$HOME/yazio-exporter"
   ```

## 3. Install and verify the exporter

In Termux, run the following from the source folder. Installing from `.` uses the updated checkout with the hidden password prompt.

```sh
cd "$HOME/yazio-exporter" &&
python -m venv .venv &&
. .venv/bin/activate &&
python -m pip install . &&
python -m pip check &&
yazio-exporter export-all --help
```

The help output should say **“Prompts for your Yazio password.”** If the usage line lists `password` as a positional argument, repeat the source transfer and install steps with the updated checkout before signing in.

## 4. Export your data

Replace `you@example.com` with your YAZIO email address and run this in Termux.

```sh
yazio-exporter export-all you@example.com -o "$HOME/yazio-export"
```

When `Yazio password:` appears, type your password and press Enter. The screen stays blank while you type. Leave Termux open until you see `Export complete!`. This command keeps the access token in memory for the export.

## 5. Find your exported files

```sh
ls -lh "$HOME/yazio-export"
cat "$HOME/yazio-export/summary.txt"
```

- `days.json` contains your diary, including food, exercise, and water.
- `profile.json`, `weight.json`, and `nutrients.json` contain your profile, weight history, and nutrient history.
- `products.json` contains product and recipe details. `summary.txt` reports the date range and record counts.

Keep the files under `$HOME/yazio-export`. They contain readable personal data. Review `llm_prompt.txt` before sharing it, since it contains details from the export. Back up any files you want to retain before clearing Termux’s data or uninstalling it. [Termux private storage documentation](https://github.com/termux/termux-tools/blob/master/doc/termux.1.md.in)

## Run it again later

In a new Termux session, use a dated output folder to keep your earlier export.

```sh
. "$HOME/yazio-exporter/.venv/bin/activate"
yazio-exporter export-all you@example.com -o "$HOME/yazio-export-$(date +%Y%m%d-%H%M%S)"
```

## If something fails

- **Termux says `File has unexpected size` or `Mirror sync in progress?`** The package index download differs from the size recorded by the repository. Run `termux-change-repo`, choose **Single mirror**, then choose **packages.termux.dev**. Use the arrow keys and Enter to confirm. After the menu closes, retry the commands in step 1. If you already completed `pkg upgrade`, run `pkg update && pkg install python python-pip python-ensurepip-wheels && python --version`. [Termux package management](https://github.com/termux/termux-packages/wiki/package-management) · [Official mirror list](https://github.com/termux/termux-packages/wiki/Mirrors)
- **The archive is missing.** Run `ls "$HOME/storage/downloads"` in Termux. Confirm the copy is in the phone’s **Download** folder and has the exact filename `yazio-exporter-source.tar.gz`.
- **Termux cannot find `yazio-exporter`.** Activate the virtual environment as shown above. If `.venv` is missing, repeat step 3.
- **YAZIO sign-in returns HTTP 400.** This status alone does not establish whether the password is wrong. While you still have access to your diary, check **Profile → Settings → Account** for the account email. If you’re unsure whether your diary is linked to an account, keep your current session open. To verify the password, use **I Already Have an Account → Continue with e-mail** in the official YAZIO app. If that fails, use **Forgot Password?** on the same screen. A successful **Continue with Google** sign-in only confirms access through Google. [YAZIO account guidance](https://help.yazio.com/hc/en-us/articles/33730846173201-How-can-I-use-my-Yazio-account-on-a-new-device) · [YAZIO password reset](https://help.yazio.com/hc/en-us/articles/205007551-I-forgot-my-password-What-should-I-do)
- **Email sign-in works in YAZIO but the exporter still fails.** Double-check the email in the Termux command and re-enter the password at the hidden prompt once. If the error persists, request your export through Max in YAZIO Support. [YAZIO data export instructions](https://help.yazio.com/hc/en-us/articles/52664956728337-Can-I-export-my-data-from-Yazio)
- **Termux reports that the output storage cannot keep files private.** Use the `"$HOME/yazio-export"` path from step 4.
