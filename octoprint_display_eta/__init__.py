import threading
import octoprint.plugin
from octoprint.util import RepeatedTimer

from datetime import datetime, timedelta
from babel import default_locale, localedata
from babel.dates import format_datetime
import flask


class DisplayETAPlugin(octoprint.plugin.AssetPlugin,
                       octoprint.plugin.EventHandlerPlugin,
                       octoprint.plugin.ProgressPlugin,
                       octoprint.plugin.SettingsPlugin,
                       octoprint.plugin.StartupPlugin,
                       octoprint.plugin.TemplatePlugin,
                       octoprint.plugin.SimpleApiPlugin,
                       octoprint.plugin.RestartNeedingPlugin,):

    def __init__(self):
        self._eta_lock = threading.RLock()
        self.eta_string = "-"
        self.print_finished = False

    #######################
    # StartupPlugin Mixin #
    #######################
    # Function to run after OctoPrint starts, used to initialise variables
    def on_after_startup(self):
        # Create a string to store the latest ETA
        self.eta_string = "-"
        self.print_finished = False

        # Check if the user has chosen to display the ETA on the printer LCD
        self.doM117 = self._settings.get(['displayOnPrinter'])

        # Check if the user wants M117 only whilst printing
        self.doM117OnlyWhilstPrinting = self._settings.get(['m117OnlyWhilstPrinting'])
        # Check for custom time string
        if (self._settings.get(["customTimeStringEnable"]) is True) and (len(self._settings.get(["customTimeString"])) > 0):
            self.CustomTimeFormat = self._settings.get(["customTimeString"])
        # Else check if the user has chosen to use 24hr time
        elif self._settings.get(['time24hr']) is True:

            # See http://babel.pocoo.org/en/latest/dates.html#time-fields
            self.CustomTimeFormat = "HH:mm:ss"
        else:
            # See http://babel.pocoo.org/en/latest/dates.html#time-fields
            self.CustomTimeFormat = "hh:mm:ss a"

        # Check if the user has chosen to remove colons from the ETA displayed on the printer LCD
        self.replaceColons = self._settings.get(['removeColons'])

        # Load the set interval in seconds between updating the ETA value
        self.update_interval = self._settings.get(['updateInterval'])
        # Create a RepeatedTimer object to run calculate_eta every update_interval seconds, eg every 10 seconds
        self.timer = RepeatedTimer(self.update_interval, DisplayETAPlugin.calculate_eta, args=[self], run_first=True, )

    ########################
    # SettingsPlugin Mixin #
    ########################
    # Function to return the default values for all settings for this plugin
    def get_settings_defaults(self):
        return dict(
            time24hr=False,
            displayOnPrinter=True,
            m117OnlyWhilstPrinting=False,
            removeColons=False,
            updateInterval=10.0,
            customTimeStringEnable=False,
            customTimeString="hh:mm:ss a",
            locale=(
                default_locale('LC_TIME')
                if len(default_locale('LC_TIME')) > 0 and (default_locale('LC_TIME') in localedata.locale_identifiers())
                else "en_US"
            )
        )

    # Function to run when the settings are saved
    def on_settings_save(self, data):
        # Store the new settings values for easy access
        octoprint.plugin.SettingsPlugin.on_settings_save(self, data)

        # Check if the user has chosen a custom time string
        if (self._settings.get(["customTimeStringEnable"]) is True) and (len(self._settings.get(["customTimeString"])) > 0):
            self._logger.debug('CTS = True')
            self.CustomTimeFormat = self._settings.get(["customTimeString"])
        # Else check if the user has chosen to use 24hr time
        elif self._settings.get(["time24hr"]) is True:
            self._logger.debug('24HR = True')
            # See http://babel.pocoo.org/en/latest/dates.html#time-fields for details on the time format
            self.CustomTimeFormat = "HH:mm:ss"
        else:
            self._logger.debug('24HR = False')
            # See http://babel.pocoo.org/en/latest/dates.html#time-fields for details on the time format
            self.CustomTimeFormat = "hh:mm:ss a"

        # Check if the user has chosen to display the ETA on the printer LCD
        if self._settings.get(["displayOnPrinter"]) is True:
            self._logger.debug('M117 = True')
            self.doM117 = True
        else:
            self.doM117 = False
            self._logger.debug('M117 = False')

        self.doM117OnlyWhilstPrinting = self._settings.get(['m117OnlyWhilstPrinting'])
        self._logger.debug('M117 only whilst printing: {}'.format(self.doM117OnlyWhilstPrinting))

        # Check if the user has chosen to remove colons from the ETA displayed on the printer LCD
        if self._settings.get(["removeColons"]) is True:
            self.replaceColons = True
            self._logger.debug('self.replaceColons = True')
        else:
            self.replaceColons = False

        # Store what the new updateInterval is
        self.update_interval = self._settings.get(['updateInterval'])

    ########################
    # TemplatePlugin Mixin #
    ########################
    # Function to inform OctoPrint what parts of the UI we will be binding to
    def get_template_configs(self):
        return [
            # We bind to the settings to allow us to show a settings page to the user
            dict(type="settings", custom_bindings=False)
        ]

    # Function to pass the 'version' variable to template
    def get_template_vars(self):
        return dict(
            version=self._plugin_version
        )

    def is_template_autoescaped(self):
        return True

    ########################
    # ProgressPlugin Mixin #
    ########################
    # Function to be called by OctoPrint on print progress
    def on_print_progress(self, storage, path, progress):
        self._logger.debug('on_print_progress called')
        if self.print_finished:
            self._logger.debug('ignoring print progress after print finished')
            return
        # Calculate the ETA and push it to the Web UI and printer LCD (if enabled)
        self.calculate_eta()
        self._logger.debug('reached end of on_print_progress')

    ############################
    # EventHandlerPlugin Mixin #
    ############################
    # Function to be called by OctoPrint when an event occurs
    def on_event(self, event, payload):
        self._logger.debug('event is {}'.format(event))
        if event == octoprint.events.Events.CLIENT_AUTHED:
            self._plugin_manager.send_plugin_message(self._identifier, dict(eta_string=self.eta_string))
            return
        # Check if the event is PrintStarted, PrintResumed, or FileSelected
        if (
            event == octoprint.events.Events.PRINT_STARTED
            or event == octoprint.events.Events.PRINT_RESUMED
            or event == octoprint.events.Events.FILE_SELECTED
        ):
            self._logger.debug('event is PrintStarted, PrintResumed, or FileSelected. Calling calculate_eta')
            with self._eta_lock:
                self.print_finished = False
                # Stop the timer
                self.timer.cancel()
                # Calculate the ETA and push it to the Web UI and printer LCD (if enabled)
                self.calculate_eta()
                # Get the updateInterval from the settings
                self.update_interval = self._settings.get(['updateInterval'])
                # Redefine the timer with the new updateInterval
                if event == octoprint.events.Events.FILE_SELECTED:
                    interval = 1
                else:
                    interval = self.update_interval
                self.timer = RepeatedTimer(interval, DisplayETAPlugin.calculate_eta, args=[self], run_first=True)
                # Start the timer
                self.timer.start()
            self._logger.debug('reached end of on_event')
        elif event == octoprint.events.Events.PRINT_DONE:
            self._logger.debug('print done event received')
            with self._eta_lock:
                # Stop the timer
                self.timer.cancel()
                self.print_finished = True
                finish_time = datetime.today()
                self.eta_string = self._format_eta(finish_time, finish_time)
                # Push the finish time to the Web UI and printer LCD
                self.update_eta()
        # If the event stops printing without finishing or deselects the file
        elif (
            event == octoprint.events.Events.PRINT_PAUSED
            or event == octoprint.events.Events.PRINT_CANCELLED
            or event == octoprint.events.Events.PRINT_FAILED
            or event == octoprint.events.Events.FILE_DESELECTED
        ):
            self._logger.debug('not printing event received')
            with self._eta_lock:
                # Stop the timer
                self.timer.cancel()
                self.print_finished = False
                # Set the current ETA to "-"
                self.eta_string = "-"
                # Push the ETA to the Web UI and printer LCD
                self.update_eta()

    #########################
    # SimpleApiPlugin Mixin #
    #########################
    def is_api_protected(self):
        return True

    # Function to return a list of commands that we accept through the POST endpoint of the API for this plugin
    def get_api_commands(self):
        return dict(
            current_eta=[],
            update_eta=[]
        )

    # Function for OctoPrint to call when a request is sent to the POST endpoint of the API for this plugin
    def on_api_command(self, command, data):
        # If the command sent to the API is current_eta
        if command == 'current_eta':
            # Return the current eta_string
            return flask.jsonify({'eta': self.eta_string}), 200
        # If the command sent to the API is update_eta
        if command == 'update_eta':
            # Store the current eta_string
            old_eta = self.eta_string
            # Calculate the ETA and push it to the Web UI and printer LCD (if enabled)
            self.calculate_eta()
            # Return the old eta_string and the newly calculated eta_string
            return flask.jsonify({'eta': self.eta_string, 'old_eta': old_eta}), 200

    # Function for OctoPrint to call when a request is sent to the GET endpoint of the API for this plugin
    def on_api_get(self, request):
        # Check if the request includes the command parameter
        if 'command' not in request.values:
            # If the command parameter is not present, return an error
            return "Error, please include the command parameter", 400
        # Create a list of commands that we accept
        recognised_commands = ['current_eta', 'update_eta']
        # Store the value of the command parameter
        command = request.values['command']
        # Check if the command is a supported one
        if command not in recognised_commands:
            # If the command isn't supported, return an error
            return "Error, unrecognised command", 400
        # If the command sent to the API is current_eta
        if command == 'current_eta':
            # Return the current eta_string
            return flask.jsonify({'eta': self.eta_string}), 200
        # If the command sent to the API is update_eta
        if command == 'update_eta':
            # Store the current eta_string
            old_eta = self.eta_string
            # Calculate the ETA and push it to the Web UI and printer LCD (if enabled)
            self.calculate_eta()
            # Return the old eta_string and the newly calculated eta_string
            return flask.jsonify({'eta': self.eta_string, 'old_eta': old_eta}), 200

    #####################
    # AssetPlugin Mixin #
    #####################
    # Function to tell OctoPrint what assets we need loaded in the Web UI
    def get_assets(self):
        return {
            "js": ["js/display_eta.js"]
        }

    ####################
    # Custom functions #
    ####################
    def _format_eta(self, finish_time, current_time=None):
        if current_time is None:
            current_time = datetime.today()
        locale = self._settings.get(['locale'])
        # Format the time according to the user's choice (either 12hr / 24hr time or custom time string)
        strtime = format_datetime(finish_time, format=self.CustomTimeFormat, locale=locale)
        self._logger.debug('strtime = ' + strtime)
        # Create an empty string to store the finish date for the print
        strdate = ""
        day_diff = (finish_time.date() - current_time.date()).days
        if day_diff == 1:
            # If the print will finish tomorrow
            strdate = " Tomorrow"
        elif day_diff > 1:
            # If the print will finish after tomorrow
            strdate = " " + format_datetime(finish_time, format="EEE d", locale=locale)
        return strtime + strdate

    # Function to calculate and update the ETA
    def calculate_eta(self, do_update_eta=True):
        self._logger.debug('calculate_eta called')
        with self._eta_lock:
            if self.print_finished:
                self._logger.debug('print already finished, preserving finish time')
                return

            # Get the current printer data, which should include the time left for the current print
            current_data = self._printer.get_current_data()
            job_data = self._printer.get_current_job()
            # Check if the time left for the current print is included in the data returned

            self._logger.debug(current_data)

            progress_data = current_data.get("progress") or {}
            print_time_left = progress_data.get("printTimeLeft")

            if print_time_left is not None:
                time_left = print_time_left
            else:
                time_left = job_data.get("estimatedPrintTime") or None

            if time_left is None:
                self._logger.debug('failed to find valid time left')
                return "-"

            # Get the current time and date
            current_time = datetime.today()
            # Add the time left for the current print to the current time and date
            finish_time = current_time + timedelta(0, time_left)
            # Join formatted time and date and store it as eta_string
            self.eta_string = self._format_eta(finish_time, current_time)
            self._logger.debug('reached end of calculate_eta')

            if do_update_eta is True:
                # Push the ETA to the Web UI and printer LCD (if enabled)
                self.update_eta()
            return

    # Function to push the current ETA to the Web UI and printer LCD (if enabled)
    def update_eta(self):
        # Send the current ETA to the Web UI
        self._plugin_manager.send_plugin_message(self._identifier, dict(eta_string=self.eta_string))
        # Check if the user has chosen to display the ETA on the printer LCD
        if self.doM117 is True and (self._printer.is_printing() or not self.doM117OnlyWhilstPrinting):
            # Check if the user has chosen to remove colons from the output to the printer LCD
            if self.replaceColons is True:
                # Send the ETA to the printer LCD, minus the colons
                self._printer.commands("M117 {}".format(self.eta_string.replace(":", " ")))
            else:
                # Send the ETA to the printer LCD
                self._printer.commands("M117 {}".format(self.eta_string))
        return

    # Function to tell OctoPrint how to update the plugin
    def get_update_information(self):
        return dict(
            display_eta=dict(
                displayName=self._plugin_name,
                displayVersion=self._plugin_version,
                type="github_release",
                current=self._plugin_version,
                user="Cyclenerd",
                repo="Octoprint-Display-ETA",
                pip="https://github.com/Cyclenerd/Octoprint-Display-ETA/archive/{target}.zip"
            )
        )


__plugin_name__ = "OctoPrint Display ETA"
__plugin_implementation__ = DisplayETAPlugin()
__plugin_pythoncompat__ = ">=3.9,<4"

__plugin_hooks__ = {
    "octoprint.plugin.softwareupdate.check_config": __plugin_implementation__.get_update_information
}
