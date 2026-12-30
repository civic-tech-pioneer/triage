"""One-change mutants for the live S652 proof's behavioural assertions."""
import copy
import unittest

from proof.S652 import (assert_answer, assert_first_comparison,
                        assert_next_comparer, assert_rating_and_carried)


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

    def test_baseline_and_four_mutants(self):
        assert_first_comparison(self.order, self.standings, self.pair, self.items)
        assert_rating_and_carried(self.ratings, self.carried, 'item:a', 'item:a', 'scale:1', 'question:1')
        assert_answer(self.tested, 'item:a', 'question:1')
        assert_next_comparer('pair:1', 'pair:2', 'pair:2')

        uncounted = copy.deepcopy(self.order)
        uncounted[0]['comparisons'] = 0
        with self.assertRaises(AssertionError):
            assert_first_comparison(uncounted, self.standings, self.pair, self.items)
        with self.assertRaises(AssertionError):
            assert_rating_and_carried(self.ratings, self.carried[1:], 'item:a', 'item:a', 'scale:1', 'question:1')
        wrong_holds = copy.deepcopy(self.tested)
        wrong_holds[0]['holds-up'] = 4200
        with self.assertRaises(AssertionError):
            assert_answer(wrong_holds, 'item:a', 'question:1')
        with self.assertRaises(AssertionError):
            assert_next_comparer('pair:1', 'pair:2', 'pair:1')


if __name__ == '__main__':
    unittest.main()
