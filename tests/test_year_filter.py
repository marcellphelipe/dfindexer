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


def test_strip_season_descriptors_from_original_title():
    from utils.text import strip_season_descriptors as strip
    assert strip('Segunda Temporada - Dark Matter') == 'Dark Matter'
    assert strip('Dark Matter - Completa') == 'Dark Matter'
    assert strip('Dark Matter - 2ª Temporada') == 'Dark Matter'
    assert strip('Arcane - 1ª e 2ª Temporada') == 'Arcane'
    assert strip('The Last of Us') == 'The Last of Us'
    assert strip('A Primeira Temporada') == ''


def test_duplicate_prefers_page_of_the_torrents_season():
    from api.indexer_service import IndexerServiceAsync
    h = 'a' * 40
    complete = {'info_hash': h, 'title_processed': 'Dark.Matter.S02E08.2015', 'details': 'https://r/dark-matter-torrent/'}
    season = {'info_hash': h, 'title_processed': 'Dark.Matter.S02E08.2016', 'details': 'https://r/dark-matter-2-temporada-torrent/'}
    ranged = {'info_hash': h, 'title_processed': 'Dark.Matter.S02E08.2015', 'details': 'https://r/dark-matter-1-ate-3-temporada-imax/'}
    other = {'info_hash': 'b' * 40, 'title_processed': 'X', 'details': 'https://r/x/'}
    for order in ([complete, other, season, ranged], [ranged, season, other, complete], [season, complete, ranged, other]):
        out = IndexerServiceAsync._dedupe_by_info_hash(list(order))
        assert len(out) == 2
        assert [t for t in out if t['info_hash'] == h][0] is season


def test_multi_season_page_episodes_take_their_seasons_year():
    from api.indexer_service import _align_season_years
    s3_page = 'https://r/dark-matter-3-temporada-torrent/'
    range_page = 'https://r/dark-matter-1-ate-3-temporada-imax/'
    torrents = [
        {'title': 'Dark.Matter.S03E01.2017.WEB-DL.720p [Brazilian] [Eng]', 'details': s3_page},
        {'title': 'Dark.Matter.S03E07.2015.WEB-DL.720P [Brazilian] [Eng]', 'details': range_page},
        {'title': 'Dark.Matter.S01E01.2015.WEB-DL.720P [Brazilian]', 'details': range_page},
        {'title': 'Other.Show.S03E07.2015.720p', 'details': range_page},
        {'title': 'Dark.Matter.2015.WEB-DL.720P', 'details': range_page},
    ]
    _align_season_years(torrents)
    assert [t['title'] for t in torrents] == [
        'Dark.Matter.S03E01.2017.WEB-DL.720p [Brazilian] [Eng]',
        'Dark.Matter.S03E07.2017.WEB-DL.720P [Brazilian] [Eng]',
        'Dark.Matter.S01E01.2015.WEB-DL.720P [Brazilian]',
        'Other.Show.S03E07.2015.720p',
        'Dark.Matter.2015.WEB-DL.720P',
    ]
