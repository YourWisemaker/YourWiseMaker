"""Run: python3 scripts/test_stats_card.py"""
from stats_card import COMMITS, check_drop, render

published = render([(COMMITS, 1958)])
check_drop([(COMMITS, 1900)], published)
try:
    check_drop([(COMMITS, 927)], published)
except SystemExit:
    print("ok")
else:
    raise AssertionError("a drop from 1,958 to 927 must not publish")
