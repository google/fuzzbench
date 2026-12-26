# Copyright 2020 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions andsss
# limitations under the License.
"""Tests for experiment_results.py"""
from unittest import mock

import pandas as pd

from analysis import experiment_results
from analysis import test_data_utils


@mock.patch('common.benchmark_config.get_config', return_value={})
def test_linkify_fuzzer_names_in_ranking(_):
    """Tests turning fuzzer names into links."""
    experiment_df = test_data_utils.create_experiment_data()
    results = experiment_results.ExperimentResults(experiment_df,
                                                   coverage_dict=None,
                                                   output_directory=None,
                                                   plotter=None)
    ranking = results.rank_by_median_and_average_rank

    ranking = results.linkify_names(ranking)

    assert ranking.index[0] == (
        '<a href="https://github.com/google/fuzzbench/blob/'
        'master/fuzzers/afl">afl</a>')


@mock.patch('common.benchmark_config.get_config', return_value={})
def test_rank_by_stat_test_wins_and_average_rank(_):
    """Tests that the experiment level ranking uses the average rank of the
    per benchmark stat test wins, not the number of first places."""
    # Per benchmark stat test wins: A is first on two benchmarks but last on
    # the other two, while B is always first or second.
    # Average ranks: B 1.5, A 2.0, C 2.5. First places: A 2, B 2, C 0.
    stat_test_wins = {
        'b1': {
            'A': 3,
            'B': 2,
            'C': 1
        },
        'b2': {
            'A': 3,
            'B': 2,
            'C': 1
        },
        'b3': {
            'A': 0,
            'B': 2,
            'C': 1
        },
        'b4': {
            'A': 0,
            'B': 2,
            'C': 1
        },
    }

    def fake_stat_test_wins(snapshot_df, key):
        del key
        return pd.Series(stat_test_wins[snapshot_df.benchmark.iloc[0]])

    experiment_df = pd.concat([
        test_data_utils.create_trial_data(trial_id, benchmark, fuzzer, 10, 100,
                                          'test_experiment', 'gs://bucket')
        for trial_id, (benchmark, fuzzer) in enumerate(
            (b, f) for b in stat_test_wins for f in 'ABC')
    ])
    results = experiment_results.ExperimentResults(experiment_df,
                                                   coverage_dict=None,
                                                   output_directory=None,
                                                   plotter=None)
    with mock.patch('analysis.data_utils.benchmark_rank_by_stat_test_wins',
                    fake_stat_test_wins):
        ranking = results.rank_by_stat_test_wins_and_average_rank

    assert ranking.name == 'average rank'
    assert list(ranking.index) == ['B', 'A', 'C']
    assert ranking['B'] == 1.5
    assert ranking['A'] == 2.0
    assert ranking['C'] == 2.5
