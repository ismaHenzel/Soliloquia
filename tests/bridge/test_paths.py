"""Where the app writes, which is the one thing this module promises.

`preferences.py` used to learn the folder by importing `diary_store.py`. It
now asks here instead, and what makes that safe is that both files still land
in the same place.
"""

from diario.paths import default_data_file, default_preferences_file


def test_the_two_files_the_app_writes_share_a_folder():
    assert default_preferences_file().parent == default_data_file().parent


def test_the_diary_and_the_preferences_keep_their_names():
    assert default_data_file().name == "diary.enc"
    assert default_preferences_file().name == "preferences.json"
