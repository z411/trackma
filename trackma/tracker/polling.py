# This file is part of Trackma.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
#

import os
import subprocess
import time

from trackma import utils
from trackma.tracker import tracker


class PollingTracker(tracker.TrackerBase):
    name = 'Tracker (polling)'

    def get_playing_file(self, watch_dirs, players):
        cmd = [
            'lsof',
            '-w',  # suppress warnings (the man-page is ambiguous here but it's -w)
            '-F', 'n',  # output only the name
            '-c', f'/{players}/',  # match process (extended regex)
        ]

        try:
            output = subprocess.check_output(cmd, text=True)
        except subprocess.CalledProcessError as e:
            if e.returncode == 1:
                # No open handles found
                return None
        except (OSError, subprocess.CalledProcessError) as e:
            self.msg.warn("Couldn't execute lsof. Disabling tracker.")
            self.msg.warn("lsof error: " + str(e))
            self.disable()
            return None

        for line in output.splitlines():
            if line[0] == 'n' and utils.is_media(line) and \
                line[1:].startswith(tuple(watch_dirs)):

                return os.path.basename(line[1:])

        return None

    def observe(self, config, watch_dirs):
        self.msg.info("pyinotify not available; using polling (slow).")
        while self.active:
            # This runs the tracker and update the playing show if necessary
            filename = self.get_playing_file(
                watch_dirs, config['tracker_process'])
            (state, show_tuple) = self._get_playing_show(filename)
            self.update_show_if_needed(state, show_tuple)

            # Wait for the interval before running check again
            time.sleep(config['tracker_interval'])
