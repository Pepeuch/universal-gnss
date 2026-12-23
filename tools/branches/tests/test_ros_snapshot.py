"""Authenticated Lyrical snapshot, coherent base selection, and drift rejection."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
IMAGE = 'ros:lyrical-ros-base@sha256:2c189bf7c3778598c7e3146caaad8a5bef6c68a35994656ba1374248e8bab65f'
SNAPSHOT = 'http://snapshots.ros.org/lyrical/2026-10-05/ubuntu'
FINGERPRINT = '4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA'
SCRIPT = ROOT / 'docker/ros/lyrical-snapshot.sh'
RECIPES = ('Dockerfile', '.devcontainer/Dockerfile', 'tools/branches/Dockerfile.validation')


def shell_body(script):
    return '\n'.join(line for line in script.splitlines() if not line.startswith('#')).replace('\\\n', '')


class RosSnapshotTests(unittest.TestCase):
    def test_all_docker_environments_use_the_same_authenticated_bootstrap(self):
        expected = shell_body(SCRIPT.read_text()).splitlines()
        for path in RECIPES:
            text = (ROOT / path).read_text()
            with self.subTest(path=path):
                self.assertIn('FROM ' + IMAGE + ' AS ros-lyrical\n', text)
                self.assertIn('FROM ros:kilted-ros-base AS ros-kilted\n', text)
                block = text.split('# BEGIN Lyrical snapshot', 1)[1].split('# END Lyrical snapshot', 1)[0]
                self.assertIn('SHELL ["/bin/bash", "-o", "pipefail", "-c"]', block)
                actual = block.split('RUN ', 1)[1].strip().split('; \\\n    ')
                self.assertEqual(actual, expected)
                subprocess.run(['bash', '-n'], input='\n'.join(actual), text=True, check=True)
                self.assertIn('FROM ros-${ROS_DISTRO}', text)
                # No later FROM may select the mobile Lyrical tag directly.
                self.assertNotRegex(text, r'(?m)^FROM ros:(?:lyrical|\$\{ROS_DISTRO\})-ros-base(?:\s|$)')
        production = (ROOT / 'Dockerfile').read_text()
        self.assertIn('FROM ros-${ROS_DISTRO} AS builder', production)
        self.assertIn('FROM ros-${ROS_DISTRO} AS runtime', production)

    def test_ros_workflow_bootstraps_before_installation_and_build(self):
        workflow = yaml.load((ROOT / '.github/workflows/ros2-lyrical.yml').read_text(), Loader=yaml.BaseLoader)
        job = workflow['jobs']['lyrical-build-and-test']
        self.assertEqual(job['container']['image'], IMAGE)
        setup = job['steps'][1]['run']
        self.assertLess(setup.index('bash docker/ros/lyrical-snapshot.sh'), setup.index('apt-get install'))
        self.assertIn('runuser -u universal-gnss-ci -- env', job['steps'][-1]['run'])
        # The release workflow must continue to build Kilted as well as Lyrical.
        release = yaml.load((ROOT / '.github/workflows/docker-release.yml').read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(release['jobs']['build-release-index']['strategy']['matrix']['ros_distro'], ['kilted', 'lyrical'])

    def run_bootstrap(self, *, sites=SNAPSHOT, fingerprint=FINGERPRINT, failure='none'):
        # Run the real shell with only system operations substituted. Paths stay
        # in a temporary directory; no system files, network or privileges needed.
        with tempfile.TemporaryDirectory() as directory:
            script = SCRIPT.read_text().replace('/usr/share/keyrings', directory).replace('/etc/apt/sources.list.d', directory)
            prefix = '''
curl() { test "$1" = --proto; test "$2" = '=https'; test "$3" = --proto-redir; test "$4" = '=https'; [[ "$FAILURE" != curl ]] || return 17; }
gpg() { [[ "$FAILURE" != gpg ]] || return 17; printf 'fpr:::::::::%s:\\n' "$FINGERPRINT"; }
apt-get() {
  [[ "$1" != "$FAILURE" ]] || return 17
  if [[ "$1" == indextargets ]]; then printf '%s\\n' "$SITES"; fi
}
'''
            return subprocess.run(['bash', '--noprofile', '--norc', '-c', prefix + script],
                                  env={**os.environ, 'ROS_DISTRO': 'lyrical', 'SITES': sites,
                                       'FINGERPRINT': fingerprint, 'FAILURE': failure},
                                  text=True, capture_output=True)

    def test_authenticated_snapshot_and_ubuntu_indexes_are_accepted(self):
        result = self.run_bootstrap(sites=SNAPSHOT + '\nhttp://archive.ubuntu.com/ubuntu\nhttp://security.ubuntu.com/ubuntu')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_mobile_testing_or_another_snapshot_index_is_rejected(self):
        for site in ('http://packages.ros.org/ros2/ubuntu', 'http://packages.ros.org/ros2-testing/ubuntu',
                     'http://repo.ros2.org/ubuntu/main', 'http://snapshots.ros.org/lyrical/2026-12-04/ubuntu'):
            with self.subTest(site=site):
                self.assertNotEqual(self.run_bootstrap(sites=SNAPSHOT + '\n' + site).returncode, 0)
        self.assertNotEqual(self.run_bootstrap(sites='').returncode, 0)

    def test_key_and_apt_failures_are_fatal(self):
        for failure in ('curl', 'gpg', 'update', 'indextargets'):
            with self.subTest(failure=failure):
                self.assertEqual(self.run_bootstrap(failure=failure).returncode, 17)
        self.assertNotEqual(self.run_bootstrap(fingerprint='0' * 40).returncode, 0)

    def test_no_authentication_or_tls_bypass(self):
        sources = SCRIPT.read_text() + ''.join((ROOT / path).read_text() for path in RECIPES)
        for pattern in (r'--allow-unauthenticated', r'trusted\s*[:=]\s*(?:yes|true)',
                        r'AllowInsecureRepositories', r'AllowUnauthenticated', r'Verify-(?:Peer|Host)\s*[=:]\s*false',
                        r'curl\s+[^\n]*\s(?:-k|--insecure)\b'):
            self.assertNotRegex(sources, pattern)
        self.assertIn('Signed-By: $key', SCRIPT.read_text())
        self.assertIn('APT::Update::Error-Mode=any', SCRIPT.read_text())


if __name__ == '__main__':
    unittest.main()
