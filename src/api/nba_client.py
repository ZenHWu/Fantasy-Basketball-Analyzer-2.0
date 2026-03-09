"""
NBA Stats API client wrapping nba_api endpoints.
Reference: https://github.com/swar/nba_api
"""

import time
import pandas as pd
from nba_api.stats.static import players, teams
from nba_api.stats.endpoints import (
    playergamelog,
    playercareerstats,
    leaguedashplayerstats,
    leaguegamelog,
    leagueleaders,
    commonplayerinfo,
    scoreboardv2,
    leaguedashteamstats,
)


# stats.nba.com rate-limits aggressively — add a small delay between calls
DEFAULT_DELAY = 0.6  # seconds


def get_all_players(active_only: bool = True) -> pd.DataFrame:
    """Return a DataFrame of all (active) NBA players."""
    all_players = players.get_players()
    df = pd.DataFrame(all_players)
    if active_only:
        df = df[df["is_active"] == True]
    return df.reset_index(drop=True)


def get_all_teams() -> pd.DataFrame:
    """Return a DataFrame of all NBA teams."""
    return pd.DataFrame(teams.get_teams())


def find_player(name: str) -> dict | None:
    """Find a player by (partial) name. Returns the first match or None."""
    results = players.find_players_by_full_name(name)
    return results[0] if results else None


def get_player_career_stats(player_id: int) -> dict[str, pd.DataFrame]:
    """
    Fetch career stats for a player.
    Returns a dict with keys: 'season_totals', 'career_totals', 'season_rankings'.
    """
    time.sleep(DEFAULT_DELAY)
    career = playercareerstats.PlayerCareerStats(player_id=player_id)
    return {
        "season_totals": career.season_totals_regular_season.get_data_frame(),
        "career_totals": career.career_totals_regular_season.get_data_frame(),
        "season_rankings": career.season_rankings_regular_season.get_data_frame(),
    }


def get_player_game_log(
    player_id: int,
    season: str = "2024-25",
    season_type: str = "Regular Season",
) -> pd.DataFrame:
    """
    Fetch game-by-game log for a player.
    season format: '2024-25'
    season_type: 'Regular Season' | 'Playoffs' | 'Pre Season'
    """
    time.sleep(DEFAULT_DELAY)
    log = playergamelog.PlayerGameLog(
        player_id=player_id,
        season=season,
        season_type_all_star=season_type,
    )
    return log.player_game_log.get_data_frame()


def get_league_player_stats(
    season: str = "2024-25",
    season_type: str = "Regular Season",
    per_mode: str = "PerGame",
) -> pd.DataFrame:
    """
    Fetch aggregated stats for all players in a season.
    per_mode: 'PerGame' | 'Totals' | 'Per36' | 'Per100Possessions' | 'MinutesPer'
    """
    time.sleep(DEFAULT_DELAY)
    stats = leaguedashplayerstats.LeagueDashPlayerStats(
        season=season,
        season_type_all_star=season_type,
        per_mode_detailed=per_mode,
    )
    return stats.league_dash_player_stats.get_data_frame()


def get_league_leaders(
    season: str = "2024-25",
    stat_category: str = "PTS",
    season_type: str = "Regular Season",
) -> pd.DataFrame:
    """
    Fetch league leaders for a given stat.
    stat_category options: PTS, REB, AST, STL, BLK, FG_PCT, FT_PCT, FG3_PCT, EFF
    """
    time.sleep(DEFAULT_DELAY)
    leaders = leagueleaders.LeagueLeaders(
        season=season,
        stat_category_abbreviation=stat_category,
        season_type_all_star=season_type,
    )
    return leaders.league_leaders.get_data_frame()


def get_player_info(player_id: int) -> pd.DataFrame:
    """Fetch biographical info for a player."""
    time.sleep(DEFAULT_DELAY)
    info = commonplayerinfo.CommonPlayerInfo(player_id=player_id)
    return info.common_player_info.get_data_frame()


def get_todays_scoreboard() -> dict[str, pd.DataFrame]:
    """Fetch today's games and scores."""
    time.sleep(DEFAULT_DELAY)
    board = scoreboardv2.ScoreboardV2()
    return {
        "game_header": board.game_header.get_data_frame(),
        "line_score": board.line_score.get_data_frame(),
        "series_standings": board.series_standings.get_data_frame(),
        "last_meeting": board.last_meeting.get_data_frame(),
    }


def get_all_player_game_logs(
    season: str = "2025-26",
    season_type: str = "Regular Season",
) -> pd.DataFrame:
    """
    Fetch every player-game record for an entire season in a single API call.
    Returns one row per player per game with all box-score columns.
    """
    time.sleep(DEFAULT_DELAY)
    gl = leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star=season_type,
        player_or_team_abbreviation="P",
    )
    return gl.league_game_log.get_data_frame()


def get_league_team_stats(
    season: str = "2024-25",
    per_mode: str = "PerGame",
) -> pd.DataFrame:
    """Fetch aggregated stats for all teams in a season."""
    time.sleep(DEFAULT_DELAY)
    stats = leaguedashteamstats.LeagueDashTeamStats(
        season=season,
        per_mode_detailed=per_mode,
    )
    return stats.league_dash_team_stats.get_data_frame()
