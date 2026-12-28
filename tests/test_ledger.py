from collections import Counter
from dataclasses import replace
from datetime import date
from itertools import permutations, product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ynab_sync.ledger import Changes, State, reconcile
from ynab_sync.transactions import BankTransaction


def seen(day, amount=-2500, payee="Shop", bank_id=None):
    return BankTransaction(date(2026, 1, day), amount, payee, bank_id)


def sync(imported, *booked, account="bank", since=1):
    """Reconcile, and keep the result as a sync would."""
    changes = reconcile(imported, list(booked), account, date(2026, 1, since))
    imported += changes.new
    return changes


def test_import_ids_tell_identical_transactions_apart():
    changes = sync([], seen(2), seen(2), seen(3))

    assert [t.import_id for t in changes.new] == [
        "YNAB:-2500:2026-01-02:1",
        "YNAB:-2500:2026-01-02:2",
        "YNAB:-2500:2026-01-03:1",
    ]


def test_a_new_twin_listed_first_does_not_take_over():
    imported = []
    sync(imported, seen(2, payee="Cafe"))

    changes = sync(imported, seen(2, payee="Bakery"), seen(2, payee="Cafe"))

    assert [(t.payee, t.import_id) for t in changes.new] == [("Bakery", "YNAB:-2500:2026-01-02:2")]


def test_the_same_id_is_the_same_transaction_under_another_name():
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    assert sync(imported, seen(2, payee="CAFE LTD LONDON", bank_id="1"), account="reconnected") == Changes()
    assert imported[0].payee == "CAFE LTD LONDON"


@pytest.mark.parametrize("payee", ["Cafe", "Bakery"])
def test_another_id_is_another_transaction(payee):
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    changes = sync(imported, seen(2, payee=payee, bank_id="2"))

    assert changes.withdrawn == imported[:1]
    assert [(t.payee, t.import_id) for t in changes.new] == [(payee, "YNAB:-2500:2026-01-02:2")]


@pytest.mark.parametrize(("before", "after"), [("1", None), (None, "1"), (None, None)])
def test_without_an_id_the_date_amount_and_payee_decide(before, after):
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id=before))

    changes = sync(imported, seen(2, payee="Bakery", bank_id=after), seen(2, payee="Cafe", bank_id=after and "2"))

    assert [t.payee for t in changes.new] == ["Bakery"] and not changes.withdrawn
    assert imported[0].bank_id == (after and "2")


def test_a_repeated_bank_id_does_not_hide_a_transaction():
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    changes = sync(
        imported,
        seen(2, payee="Bakery", bank_id="1"),
        seen(2, payee="Cafe", bank_id="1"),
        seen(3, payee="Cafe", bank_id="1"),
    )

    assert [(t.payee, t.date.day) for t in changes.new] == [("Bakery", 2), ("Cafe", 3)]
    assert not changes.withdrawn


def test_removed_transactions_keep_their_import_id():
    imported = []
    sync(imported, seen(2))
    imported[0].remove()

    [new] = sync(imported, seen(2)).new

    assert new.import_id == "YNAB:-2500:2026-01-02:2"


def test_a_transaction_only_moves_forward_through_its_states():
    [known] = sync([], seen(2)).new
    assert known.state == State.LIVE

    known.supersede()
    assert known.state == State.SUPERSEDED
    for step in (known.supersede, lambda: known.update(seen(3), "bank")):
        with pytest.raises(ValueError, match="is superseded"):
            step()

    known.remove()
    assert known.state == State.REMOVED
    for step in (known.remove, known.supersede, lambda: known.update(seen(3), "bank")):
        with pytest.raises(ValueError, match="is removed"):
            step()


def test_replaced_transactions_are_left_out():
    imported = []
    sync(imported, seen(5, bank_id="1"))
    imported[0].supersede()

    changes = sync(imported, seen(5, bank_id="1"))

    assert [t.import_id for t in changes.new] == ["YNAB:-2500:2026-01-05:2"] and not changes.withdrawn
    assert sync(imported, seen(5, bank_id="1")) == Changes()


@pytest.mark.parametrize("asked", [{"since": 1}, {"since": 5}, {"account": "reconnected"}])
@pytest.mark.parametrize("again", [seen(6, bank_id="1"), seen(5, -9, bank_id="1")])
def test_the_same_id_with_another_date_or_amount_has_changed(again, asked):
    imported = []
    sync(imported, seen(5, bank_id="1"))

    assert sync(imported, again, **asked) == Changes(changed=[(imported[0], again)])


def test_an_id_used_again_does_not_change_an_older_transaction():
    imported = []
    sync(imported, seen(5, bank_id="1"))

    changes = sync(imported, seen(9, bank_id="1"), since=6)

    assert len(changes.new) == 1 and not changes.changed and not changes.withdrawn


@pytest.mark.parametrize("asked", [{"since": 5}, {"since": 6}, {"account": "other"}])
def test_transactions_that_were_not_asked_for_are_not_withdrawn(asked):
    imported = []
    sync(imported, seen(5))

    assert not sync(imported, seen(9, -1), **asked).withdrawn


def transactions(bank_ids, max_size=8) -> st.SearchStrategy[list[BankTransaction]]:
    """Lists of booked transactions, from so few values that many look the same."""
    return st.lists(
        st.builds(
            seen,
            st.integers(2, 4),
            st.sampled_from([-2500, 900]),
            st.sampled_from(["Cafe", "Bakery"]),
            bank_ids,
        ),
        max_size=max_size,
    )


ANY_IDS = st.sampled_from([None, "1", "2", "3"])  # Missing, repeated, and used again
NO_IDS = st.none()


def described(transactions):
    return Counter((t.date, t.amount, t.payee, t.bank_id) for t in transactions)


def sync_all(imported, booked, **asked):
    """Sync, with YNAB allowing every change."""
    changes = sync(imported, *booked, **asked)
    for known, txn in changes.changed:
        known.update(txn, "bank")
    for known in changes.withdrawn:
        known.remove()
    return changes


def live(imported):
    return [t for t in imported if t.state == State.LIVE]


@given(st.lists(transactions(ANY_IDS), min_size=1, max_size=5))
def test_always_ends_up_with_what_the_bank_lists(lists):
    imported = []
    for booked in lists:
        sync_all(imported, booked)

        assert described(live(imported)) == described(booked)
        assert len({t.import_id for t in imported}) == len(imported)


def fewest_new(before, booked):
    """Work out how few have to be imported again, by trying every way to pair the two lists."""

    def usable(txn):
        return txn.bank_id and all([t.bank_id for t in each].count(txn.bank_id) <= 1 for each in (before, booked))

    def same_id(old, new):
        return usable(old) and old.bank_id == new.bank_id

    def same_content(old, new):
        looks_the_same = (old.date, old.amount, old.payee) == (new.date, new.amount, new.payee)
        return looks_the_same and not (usable(old) and usable(new))

    old_left = [old for old in before if not any(same_id(old, new) for new in booked)]
    new_left = [new for new in booked if not any(same_id(old, new) for old in before)]
    shorter, longer = sorted([old_left, new_left], key=len)
    paired = max(sum(map(same_content, shorter, order, strict=True)) for order in permutations(longer, len(shorter)))
    return len(new_left) - paired


def check_replaces_no_more_than_needed(before, booked):
    imported = []
    sync(imported, *before)
    changes = sync_all(imported, booked)

    assert described(live(imported)) == described(booked)
    assert len(changes.new) == fewest_new(before, booked), (before, booked)
    assert len(changes.withdrawn) == len(before) - len(booked) + len(changes.new)


def test_short_lists_replace_no_more_than_needed():
    """Every pair of lists of up to two transactions, rather than a random few."""
    looks = [(2, "Cafe"), (2, "Bakery"), (3, "Cafe")]
    kinds = [seen(day, payee=payee, bank_id=bank_id) for (day, payee), bank_id in product(looks, [None, "1", "2"])]
    lists = [[replace(t) for t in kind] for length in range(3) for kind in product(kinds, repeat=length)]

    for before, booked in product(lists, repeat=2):
        check_replaces_no_more_than_needed(before, booked)


@given(transactions(ANY_IDS, max_size=5), transactions(ANY_IDS, max_size=5))
def test_longer_lists_replace_no_more_than_needed(before, booked):
    check_replaces_no_more_than_needed(before, booked)


@given(transactions(ANY_IDS), transactions(ANY_IDS), st.data())
def test_the_order_of_the_list_does_not_matter(before, booked, data):
    imported = []
    sync_all(imported, before)
    sync_all(imported, booked)

    assert sync_all(imported, data.draw(st.permutations(booked))) == Changes()


@given(transactions(ANY_IDS), st.integers(2, 4), st.booleans())
def test_asking_for_fewer_days_changes_nothing(booked, since, first_day_listed):
    imported = []
    sync_all(imported, booked)

    listed = [t for t in booked if t.date.day > since or (first_day_listed and t.date.day == since)]
    assert sync_all(imported, listed, since=since) == Changes()


@given(transactions(ANY_IDS))
def test_losing_and_gaining_ids_changes_nothing(booked):
    imported = []
    sync_all(imported, booked)

    assert sync_all(imported, [replace(t, bank_id=None) for t in booked]) == Changes()
    assert sync_all(imported, booked) == Changes()


@given(transactions(NO_IDS), transactions(NO_IDS))
def test_without_ids_only_the_difference_is_replaced(before, after):
    imported = []
    sync_all(imported, before)

    changes = sync_all(imported, after)

    assert not changes.changed
    assert described(changes.new) == described(after) - described(before)
    assert described(changes.withdrawn) == described(before) - described(after)
