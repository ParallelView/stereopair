# Tips

## Save batches straight to your Downloads folder

In Firefox, open `about:debugging#/runtime/this-firefox`, click **Load Temporary
Add-on**, and select `browser-extension/manifest.json`. The extension is removed
when Firefox restarts, so reload it there for the next session.


Load the `browser-extension` directory as an unpacked extension in Chrome or
Chromium. Open the browser's Extensions page, enable **Developer mode**, click
**Load unpacked**, and select that directory. After generating a batch in Stereopair,
open **Stereopair Folder Downloads** from the browser toolbar and click
**Enable Download folder button**. Then click **Download folder** in Stereopair.
Grant access once for your Stereopair address. The button appears automatically with batch results on later visits. The browser queues individual files under
`Stereopair/<folder name> - YYYY-MM-DD/` in its Downloads directory.

## Live Stereo from another LAN device

Browsers allow capture over HTTP on localhost. A different device needs a trusted
HTTPS connection to the Stereopair host. The capture picker uses the camera or screen
of the device viewing the page. Screen sharing also depends on browser support.

1. On Ubuntu, use `hostname -I` to find your LAN IP. On a Mac, use `ipconfig getifaddr en0`. Generate certificates with
   `python3 scripts/prepare_lan_https.py 192.168.1.50`, replacing the example IP.
2. Copy **only** `~/sharp-lan-https/sharp-lan-ca.crt` to the client device and install
   it as a trusted root certificate. Keep both private keys on the host. On iOS and
   iPadOS, also enable full trust for the certificate in
   **Settings → General → About → Certificate Trust Settings**.
3. On a Mac, run the `./start_mac.sh` command that the script printed. With Docker,
   rebuild the image and recreate the container with the options below. Download
   any files you want to keep before removing an existing temp-storage container.

```bash
docker build -t sharp-local:dev .
docker stop sharp-dev
docker rm sharp-dev
docker run -d --name sharp-dev --restart unless-stopped \
  --runtime=nvidia -e NVIDIA_VISIBLE_DEVICES=all -p 8080:8080 \
  -v "$HOME/sharp-lan-https/server:/run/sharp-tls:ro" \
  -e SHARP_TLS_CERT=/run/sharp-tls/server.crt \
  -e SHARP_TLS_KEY=/run/sharp-tls/server.key sharp-local:dev
```

Open `https://192.168.1.50:8080/live` from the client device using the same IP
that you used to generate the certificate. With TLS configured this port uses
HTTPS for both local and LAN access. If the host IP changes, rerun the certificate
script with the new IP and restart the container. The existing trusted CA carries over.

## Compare depths on one image

The app shows six depths side by side under **Compare depths**. To save labeled files instead, run Stereopair from source and use:

```bash
python3 scripts/stereo_depth_sweep.py photo.jpg --depths 100 300 900
```
