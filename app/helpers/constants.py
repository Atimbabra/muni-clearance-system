DEPARTMENTS = {
    'library': {'name': 'Library',             'icon': 'bi-book',        'color': '#1a56db'},
    'finance': {'name': 'Finance & Accounts',  'icon': 'bi-credit-card', 'color': '#c9922a'},
    'faculty': {'name': 'Faculty / Department','icon': 'bi-mortarboard', 'color': '#1a7a4a'},
}

DEFAULT_CHECKLIST = {
    'library': [
        'Return all borrowed books',
        'Pay overdue library fines',
        'Return library ID card',
        'Clear lost book replacements (if any)',
    ],
    'finance': [
        'Clear all tuition fee balances',
        'Clear all miscellaneous fees',
        'Clear sports / social fees',
        'Confirm no outstanding debt',
    ],
    'faculty': [
        'Submit final thesis / project',
        'Return department equipment',
        'Complete exit interview',
        'Clear departmental dues (if any)',
        'Confirm grades are complete',
    ],
}
