from core.torrent_processor import QueryFilter


def _t(title, year='', original=''):
    return {'title_processed': title, 'original_title': original, 'year': year}


def test_rejects_same_name_other_year():
    f = QueryFilter.create_filter('Resident Evil 2026')
    assert not f(_t('Resident.Evil.Welcome.To.Raccoon.City.2021.WEB-DL.1080p', '2021'))
    assert not f(_t('Resident Evil Death Island 2023 WEB-DL 1080p', '2023'))
    assert not f(_t('Resident Evil 4 Remake 2023 WEB-DL', ''))


def test_accepts_matching_or_unknown_year():
    f = QueryFilter.create_filter('Resident Evil 2026')
    assert f(_t('Resident.Evil.2026.WEB-DL.1080p', '2026'))
    assert f(_t('Resident.Evil.WEB-DL.1080p', ''))
    assert f(_t('Resident Evil 2025 WEB-DL', '2025'))  # ±1 tolerance


def test_query_without_year_unaffected():
    f = QueryFilter.create_filter('Resident Evil')
    assert f(_t('Resident.Evil.Welcome.To.Raccoon.City.2021.WEB-DL.1080p', '2021'))


def test_query_without_year_drops_year_before_episode():
    from utils.text import query_without_year
    assert query_without_year('Dark Matter 2024 S02E08') == 'Dark Matter S02E08'
    assert query_without_year('Dark Matter 2024') == 'Dark Matter'
    assert query_without_year('1917') == '1917'
    assert query_without_year('2012 2009') == '2012'
    assert query_without_year('Dark Matter S02E08') == 'Dark Matter S02E08'


def test_episode_query_keeps_later_season_pages():
    from utils.text import filter_urls_by_query_year, torrent_year_matches_query
    urls = ['https://x/catalog/materia-escura-2-temporada-2026-27-08-2026/',
            'https://x/catalog/dark-matter-1-temporada-completa-2015/']
    assert filter_urls_by_query_year('Dark Matter 2024 S02E08', urls) == urls[:1]
    assert filter_urls_by_query_year('Dark Matter 2024', urls) == []
    assert torrent_year_matches_query('Dark Matter 2024 S02', '2026', 'Materia Escura 2026')
    assert not torrent_year_matches_query('Dark Matter 2024 S02', '2015', 'Dark Matter 2015')


def test_series_flag_allows_later_years_without_season_in_query():
    from utils.text import filter_urls_by_query_year, torrent_year_matches_query
    urls = ['https://x/catalog/materia-escura-2-temporada-2026-27-08-2026/',
            'https://x/catalog/dark-matter-1-temporada-completa-2015/']
    assert filter_urls_by_query_year('dark matter 2024', urls, series=True) == urls[:1]
    assert torrent_year_matches_query('dark matter 2024', '2026', 'Materia Escura 2026', series=True)
    assert not torrent_year_matches_query('dark matter 2024', '2015', 'Dark Matter 2015', series=True)
