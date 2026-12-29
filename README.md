# OctoPrint-Display-ETA

> [!NOTE]
> This repository is a maintained fork of [AlexVerrico/Octoprint-Display-ETA](https://github.com/AlexVerrico/Octoprint-Display-ETA), as the original repository seems to be no longer maintained.

Display the finish time of the current print as estimated by OctoPrint. The day of finish is displayed only when the current print will not finish today.
You can configure if you want to display the ETA on the printer, as well as if you want to use 12HR or 24HR time.
If this plugin causes your printer to report errors, try enabling the option "remove all colons"

![alt text](./extras/img/screenshot.png)

## Setup

Install manually via the bundled [Plugin Manager](https://docs.octoprint.org/en/master/bundledplugins/pluginmanager.html) ("... from URL") using this URL:

    https://github.com/Cyclenerd/Octoprint-Display-ETA/archive/master.zip

Some users have reported that the ETA is extremely inaccurate, please try installing [Print Time Genius](https://plugins.octoprint.org/plugins/PrintTimeGenius/) before opening a new issue.
You must have the time zone configured on the host, otherwise you will see the time in UTC.
In Debian, use the following command to set time zone:
```bash
sudo dpkg-reconfigure tzdata
```
then follow the wizard.

Day and time are printed according to the host locales.
In Debian they are configured using
```bash
sudo dpkg-reconfigure locales
```
then follow the wizard.

## API
The API endpoint is `/api/plugin/display_eta`<br/>
For general API information see the [OctoPrint Docs](https://docs.octoprint.org/en/1.6.1/api/general.html). <br/>
For GET requests, the parameters should be included as query parameters<br/>
For POST requests the parameters should be included as a JSON dictionary<br/>
The endpoint requires that the parameter "command" be sent with all requests.<br/>
The available commands are:<br/>
- `current_eta`: No additional parameters, returns a JSON dictionary containing the currently stored ETA for the current print. For example, `{"eta":"02:32:05 PM"}`
- `update_eta`: No additional parameters, recalculates the ETA then returns a JSON dictionary containing the old ETA and the new ETA for the current print. For example, `{"eta":"02:28:39 PM","old_eta":"02:28:38 PM"}`

## Contributing

Please open Pull Requests against the `master` branch.<br/>
Please ensure that you follow the style of the code (use spaces not tabs, etc)<br/>
Please include descriptive comments to assist others to understand your changes<br/>
Please open an issue to discuss what feature(s) you want to add / bug(s) you want to fix _before_ working on them, as this avoids 2 people submitting a PR for the same feature/bug.

## Linting

```bash
# Python
flake8 --ignore=W292,W503 --max-line-length=127 --exclude=.git,.venv,venv,ENV,__pycache__ --show-source --statistics .
# JavaScript (syntax check)
find . -type f -name '*.js' -not -path '*/.venv/*' -print0 | xargs -0 -n 1 node --check
```
