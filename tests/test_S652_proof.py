"""Synthetic rows check assertion wiring, not whether a real provider was called.

The served proof reads Ranking and Rating directly. The state_prior and uncounted
comparison program mutants are run against that proof in temporary copies.
"""
import copy
import json
import unittest

from proof.S652 import (assert_answer, assert_first_comparison,
                        assert_next_comparer, assert_rating_and_carried,
                        assert_ranking_prior, assert_rating_hold)


class ProofMutants(unittest.TestCase):
    def setUp(self):
        self.items = ['item:a', 'item:b', 'item:c']
        self.pair = {'a': 'item:a', 'b': 'item:b', 'id': 'pair:1'}
        self.order = [{'subject': 'item:a', 'comparisons': 1},
                      {'subject': 'item:b', 'comparisons': 1}]
        self.standings = [*copy.deepcopy(self.order), {'subject': 'item:c', 'comparisons': 0}]
        self.ratings = [{'state': 'stated', 'value': 8000}]
        self.carried = [{'subject': 'item:a', 'kind': 'rating score', 'source': 'scale:1'},
                        {'subject': 'item:a', 'kind': 'deliberation', 'source': 'question:1'}]
        self.tested = [{'subject': 'item:a', 'question': 'question:1',
                        'answer': 700, 'holds-up': 6600}]

    def test_baseline_and_two_data_mutants(self):
        assert_first_comparison(self.order, self.standings, self.pair, self.items)
        assert_rating_and_carried(self.ratings, self.carried, 'item:a', 'item:a', 'scale:1', 'question:1')
        prior_source = 'publisher/triage: rating scores@1 scale:1'
        assert_ranking_prior([{'state': 'stated', 'voice': 'agent:publisher/ranking/for:publisher/triage',
            'source': prior_source, 'value': list(json.dumps({'label': 'rating score',
            'source': prior_source}).encode())}], 'publisher/triage', 'publisher/ranking', 'scale:1')
        assert_rating_hold([{'state': 'stated', 'voice': 'agent:publisher/rating/for:publisher/triage',
            'source': 'caller:publisher/triage; deliberation answer@1 question:1', 'value': 6600}],
            'publisher/triage', 'publisher/rating', 'question:1')
        assert_answer(self.tested, 'item:a', 'question:1')
        assert_next_comparer('pair:1', 'pair:2', 'pair:2')

        # These synthetic changes prove the assertions reject bad rows. They do
        # not prove that the program writes a row to Ranking or counts a turn.
        wrong_holds = copy.deepcopy(self.tested)
        wrong_holds[0]['holds-up'] = 4200
        with self.assertRaises(AssertionError):
            assert_answer(wrong_holds, 'item:a', 'question:1')
        with self.assertRaises(AssertionError):
            assert_next_comparer('pair:1', 'pair:2', 'pair:1')


if __name__ == '__main__':
    unittest.main()
