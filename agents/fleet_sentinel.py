"""
OTHRYS Fleet Sentinel - Live vital checks for deployed services.
Monitors health endpoints and privacy compliance for QuickPercent.
"""

import unittest
from unittest.mock import patch, MagicMock
import urllib.request
import urllib.error
import json
from datetime import datetime, timezone


class PrivacyVitalCheck:
    """Check privacy endpoint availability and compliance."""
    
    def __init__(self, privacy_url: str, expected_status: int = 200):
        self.privacy_url = privacy_url
        self.expected_status = expected_status
    
    def check(self) -> dict:
        """Perform privacy endpoint check.
        
        Returns:
            dict with 'status', 'http_code', 'timestamp', 'message'
        """
        result = {
            'status': 'unknown',
            'http_code': None,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'message': ''
        }
        
        try:
            request = urllib.request.Request(
                self.privacy_url,
                method='GET',
                headers={'User-Agent': 'FleetSentinel/1.0'}
            )
            
            with urllib.request.urlopen(request, timeout=10) as response:
                result['http_code'] = response.status
                if response.status == self.expected_status:
                    result['status'] = 'pass'
                    result['message'] = f'Privacy endpoint returned {response.status}'
                else:
                    result['status'] = 'fail'
                    result['message'] = f'Privacy endpoint returned {response.status}, expected {self.expected_status}'
                    
        except urllib.error.HTTPError as e:
            result['http_code'] = e.code
            result['status'] = 'fail'
            result['message'] = f'Privacy endpoint returned HTTP {e.code}'
        except urllib.error.URLError as e:
            result['status'] = 'fail'
            result['message'] = f'Privacy endpoint unreachable: {e.reason}'
        except Exception as e:
            result['status'] = 'error'
            result['message'] = f'Privacy check error: {str(e)}'
        
        return result


class FleetSentinel:
    """Main fleet sentinel orchestrator for live vital checks."""
    
    def __init__(self, privacy_url: str = 'https://othrys.be/legal/privacy'):
        self.privacy_url = privacy_url
        self.privacy_check = PrivacyVitalCheck(privacy_url)
    
    def run_vitals(self) -> dict:
        """Run all vital checks and return results.
        
        Returns:
            dict with all check results and overall status
        """
        results = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'checks': {},
            'overall_status': 'pass'
        }
        
        # Run privacy check
        privacy_result = self.privacy_check.check()
        results['checks']['privacy'] = privacy_result
        
        if privacy_result['status'] != 'pass':
            results['overall_status'] = 'fail'
        
        return results


def main():
    """Main entry point for fleet sentinel."""
    sentinel = FleetSentinel()
    results = sentinel.run_vitals()
    print(json.dumps(results, indent=2))
    return results


class TestPrivacyVitalCheck(unittest.TestCase):
    """Tests for PrivacyVitalCheck class."""
    
    def setUp(self):
        self.privacy_url = 'https://othrys.be/legal/privacy'
        self.checker = PrivacyVitalCheck(self.privacy_url)
    
    @patch('urllib.request.urlopen')
    def test_privacy_check_pass(self, mock_urlopen):
        """Test privacy check passes on HTTP 200."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = self.checker.check()
        
        self.assertEqual(result['status'], 'pass')
        self.assertEqual(result['http_code'], 200)
        self.assertIn('Privacy endpoint returned 200', result['message'])
    
    @patch('urllib.request.urlopen')
    def test_privacy_check_fail_402(self, mock_urlopen):
        """Test privacy check fails on HTTP 402 (Payment Required)."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.HTTPError(
            self.privacy_url, 402, 'Payment Required', {}, None
        )
        
        result = self.checker.check()
        
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(result['http_code'], 402)
        self.assertIn('HTTP 402', result['message'])
    
    @patch('urllib.request.urlopen')
    def test_privacy_check_fail_404(self, mock_urlopen):
        """Test privacy check fails on HTTP 404."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.HTTPError(
            self.privacy_url, 404, 'Not Found', {}, None
        )
        
        result = self.checker.check()
        
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(result['http_code'], 404)
    
    @patch('urllib.request.urlopen')
    def test_privacy_check_unreachable(self, mock_urlopen):
        """Test privacy check handles unreachable endpoint."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError('Connection refused')
        
        result = self.checker.check()
        
        self.assertEqual(result['status'], 'fail')
        self.assertIsNone(result['http_code'])
        self.assertIn('unreachable', result['message'].lower())


class TestFleetSentinel(unittest.TestCase):
    """Tests for FleetSentinel class."""
    
    def setUp(self):
        self.privacy_url = 'https://othrys.be/legal/privacy'
        self.sentinel = FleetSentinel(self.privacy_url)
    
    @patch('agents.fleet_sentinel.PrivacyVitalCheck.check')
    def test_run_vitals_all_pass(self, mock_check):
        """Test run_vitals returns pass when all checks pass."""
        mock_check.return_value = {
            'status': 'pass',
            'http_code': 200,
            'timestamp': '2026-11-29T06:11:52+00:00',
            'message': 'Privacy endpoint returned 200'
        }
        
        results = self.sentinel.run_vitals()
        
        self.assertEqual(results['overall_status'], 'pass')
        self.assertIn('privacy', results['checks'])
        self.assertEqual(results['checks']['privacy']['status'], 'pass')
    
    @patch('agents.fleet_sentinel.PrivacyVitalCheck.check')
    def test_run_vitals_fail_on_privacy(self, mock_check):
        """Test run_vitals returns fail when privacy check fails."""
        mock_check.return_value = {
            'status': 'fail',
            'http_code': 402,
            'timestamp': '2026-11-29T06:11:52+00:00',
            'message': 'Privacy endpoint returned HTTP 402'
        }
        
        results = self.sentinel.run_vitals()
        
        self.assertEqual(results['overall_status'], 'fail')
        self.assertEqual(results['checks']['privacy']['status'], 'fail')


if __name__ == '__main__':
    main()
