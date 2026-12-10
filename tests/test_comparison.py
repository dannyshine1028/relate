"""Integration tests that execute the shipped Cypher against Relate's file store."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from releasetrace import STORE, call_relate, compare_candidates, seed_store


class ReleaseTraceTests(unittest.TestCase):
    def test_shipped_store_matches_fresh_seed_and_survives_reopen(self):
        with TemporaryDirectory() as temp:
            store = Path(temp) / 'demo.rl'
            seed_store(store)
            self.assertGreater(store.stat().st_size, 0)
            self.assertEqual(compare_candidates(store), compare_candidates(STORE))
            with self.assertRaises(FileExistsError):
                seed_store(store)
            self.assertEqual(compare_candidates(store), compare_candidates(STORE))

    def test_same_change_impacts_same_two_workflows_with_different_evidence(self):
        first, second = compare_candidates()
        self.assertEqual([first['id'], second['id']], ['RC-17', 'RC-18'])
        for candidate in (first, second):
            self.assertEqual(candidate['endpoints'], ['POST /addresses/validate'])
            self.assertEqual([flow['id'] for flow in candidate['workflows']],
                             ['checkout', 'saved-address'])
        self.assertEqual([first['passed'], second['passed']], [1, 2])

    def test_old_pass_is_context_and_future_runs_are_excluded(self):
        first, _ = compare_candidates()
        saved_address = first['workflows'][1]
        test = saved_address['tests'][0]
        self.assertEqual(saved_address['status'], 'missing')
        self.assertEqual(test['id'], 'E2E-204')
        self.assertIsNone(test['current'])
        self.assertEqual(test['runs'], [])
        self.assertEqual(test['earlier']['id'], 'run-16-204')
        self.assertEqual(test['earlier']['outcome'], 'passed')

    def test_latest_current_attempt_wins_and_first_attempt_remains_visible(self):
        _, second = compare_candidates()
        test = second['workflows'][1]['tests'][0]
        self.assertEqual(test['current']['id'], 'run-18-204-b')
        self.assertEqual(test['current']['candidate'], 'RC-18')
        self.assertEqual(test['status'], 'passed')
        self.assertEqual([run['outcome'] for run in test['runs']], ['passed', 'failed'])

    def test_missing_test_and_latest_failure_stay_visible(self):
        with TemporaryDirectory() as temp:
            store = Path(temp) / 'changed.rl'
            seed_store(store)
            call_relate('--database', store, '--mode', 'envelope', script="""
                MATCH (candidate:Candidate {id: 'RC-18'}), (test:TestCase {id: 'E2E-204'})
                CREATE (:TestRun {id: 'retry-3', outcome: 'failed', attempt: 3})
                       -[:EXECUTES]->(test);
                MATCH (test:TestCase {id: 'E2E-204'}),
                      (run:TestRun {id: 'retry-3'}), (candidate:Candidate {id: 'RC-18'})
                CREATE (run)-[:FOR_CANDIDATE]->(candidate);
                MATCH (endpoint:Endpoint {id: 'address-validation'})
                CREATE (:Workflow {id: 'business-address', name: 'Update business address'})
                       -[:CALLS]->(endpoint);
            """)
            _, second = compare_candidates(store)
            workflows = {flow['id']: flow for flow in second['workflows']}
            self.assertEqual(second['passed'], 1)
            self.assertEqual(workflows['business-address']['tests'], [])
            self.assertEqual(workflows['business-address']['status'], 'missing')
            self.assertEqual(workflows['saved-address']['status'], 'failed')


if __name__ == '__main__':
    unittest.main()
