/*
	bots_17.gsc - 17 bots + per-bot difficulty mix (personal local play).

	Load order: bots.gsc -> bots_17.gsc -> bots_adapter_pt6.gsc (by file name).
	This main() runs before bots.gsc init(); Bot Warfare only writes its defaults
	when a dvar is empty, so the values set here are kept. Re-evaluated every map.

	=== 1. Bot count (dvar bots17) ===
	  - Lobby "Setup Bots" has a count (bot_friends + bot_enemies > 0):
	      the stock bot system spawns exactly that many; Bot Warfare fill is off.
	  - Lobby bot counts are both 0:
	      Bot Warfare fills the match to 18 clients (you + 17 bots).
	  Auto-fill switch: lobby bot menu "BOT WARFARE AUTO-FILL", or "set bots17_fill 0|1"
	  (0 = Bot Warfare never fills; takes effect on the next map / map_restart).
	  bots_manage_add (Bot Warfare's end-of-match carry-over) is reset to 0 every map.
	  Full manual control: "set bots17 0" then map_restart (leaves fill dvars untouched).

	=== 2. Difficulty mix (dvar bots17_mix) ===
	  Four weights for recruit / regular / hardened / veteran, e.g.
	      set bots17_mix "2 6 6 3"
	  Bots are handed out to match the weights as closely as possible.
	  "0 0 0 0" = off: every bot uses the lobby "Bot Difficulty" like stock.

	  How: the stock function maps\mp\bots\_bot::bot_get_difficulty() is replaced.
	  Called on a bot -> that bot's own difficulty; called on anything else
	  -> the global one, computed exactly like stock. All stock combat code
	  (aim error, aim convergence, fire radius, think interval, fov, cover,
	  melee range, every "easy" branch) is reused unchanged.

	  Engine layer: of the bot_* dvars only bot_YawSpeed (turn speed) and
	  bot_MinFireTime / bot_MaxFireTime (fire delay) are read by the exe
	  (the rest are dead, see _modtools/BotEngineDiff/REPORT.md). They are
	  global dvars; the r5369 plugin plugins\botskill.dll makes them per-bot.
	  This script publishes each bot's difficulty in dvar
	  "bots17_diff_<entity number>" (0..3 = easy/normal/hard/fu, -1 = not
	  managed) for that plugin. Without the plugin the dvars are just unused.

	  Takes effect for bots that join after the change; map_restart re-deals all.
*/

#include common_scripts\utility;
#include maps\mp\_utility;

main()
{
	bots17_setup_mix();

	if ( getdvar( "bots17" ) == "0" )
	{
		return;
	}

	// lobby "Setup Bots" menu: BOT WARFARE AUTO-FILL on (1, default) / off (0)
	if ( getdvar( "bots17_fill" ) == "" )
	{
		setdvar( "bots17_fill", "1" );
	}

	// Bot Warfare handleBots() sets bots_manage_add = <bots in game> at intermission,
	// so the next map would re-add last match's bots even with fill off.
	// bots_17 owns the bot count, so drop that carry-over every map.
	setdvar( "bots_manage_add", 0 );

	ui_bots = getdvarint( "bot_friends" ) + getdvarint( "bot_enemies" );

	if ( ui_bots > 0 || getdvar( "bots17_fill" ) == "0" )
	{
		// let the stock bot system handle it, so two systems don't both add bots
		setdvar( "bots_manage_fill", 0 );
		setdvar( "bots_manage_fill_kick", 0 );
		setdvar( "bots_team_force", 0 );
		return;
	}

	// 18 client cap; mode 0 counts humans + bots -> you + 17 bots
	setdvar( "bots_manage_fill", 18 );
	setdvar( "bots_manage_fill_mode", 0 );

	// kick a bot when a friend joins, to make room
	setdvar( "bots_manage_fill_kick", 1 );

	// count spectators too, so we never try to add past the cap
	setdvar( "bots_manage_fill_spec", 1 );

	// keep teams balanced (9 v 9)
	setdvar( "bots_team", "autoassign" );
	setdvar( "bots_team_force", 1 );

	// wait at most 5s for the host before filling
	setdvar( "bots_main_waitForHostTime", 5 );
}

init()
{
	if ( level.bots17_mix_on )
	{
		level thread bots17_on_connect();
	}
}

/*
	Difficulty mix
*/
bots17_setup_mix()
{
	if ( getdvar( "bots17_mix" ) == "" )
	{
		setdvar( "bots17_mix", "0 0 0 0" );
	}

	level.bots17_diff_names = [];
	level.bots17_diff_names[ 0 ] = "easy";
	level.bots17_diff_names[ 1 ] = "normal";
	level.bots17_diff_names[ 2 ] = "hard";
	level.bots17_diff_names[ 3 ] = "fu";

	// engine-layer slots for botskill.dll: clear every map, re-published on connect
	for ( i = 0; i < 18; i++ )
	{
		setdvar( "bots17_diff_" + i, -1 );
	}

	level.bots17_mix_str = getdvar( "bots17_mix" );
	level.bots17_mix = bots17_parse_mix( level.bots17_mix_str );
	level.bots17_mix_on = isdefined( level.bots17_mix );

	if ( !level.bots17_mix_on )
	{
		return;
	}

	func = getfunction( "maps/mp/bots/_bot", "bot_get_difficulty" );

	if ( !isdefined( func ) )
	{
		println( "bots17: bot_get_difficulty not found, difficulty mix disabled" );
		level.bots17_mix_on = false;
		return;
	}

	replacefunc( func, ::bots17_get_difficulty );
	println( "bots17: difficulty mix on (" + level.bots17_mix_str + ")" );
}

bots17_parse_mix( str )
{
	toks = strtok( str, " ,;" );

	if ( toks.size != 4 )
	{
		return undefined;
	}

	weights = [];
	sum = 0;

	for ( i = 0; i < 4; i++ )
	{
		weights[ i ] = int( toks[ i ] );

		if ( weights[ i ] < 0 )
		{
			weights[ i ] = 0;
		}

		sum += weights[ i ];
	}

	if ( sum <= 0 )
	{
		return undefined;
	}

	return weights;
}

/*
	Replacement for maps\mp\bots\_bot::bot_get_difficulty().
	Must not call the original (it is detoured to this function).
*/
bots17_get_difficulty()
{
	if ( isplayer( self ) && isdefined( level.bots17_mix_on ) && level.bots17_mix_on )
	{
		if ( isdefined( self.pers ) && isdefined( self.pers[ "bots17_diff" ] ) && isdefined( self.pers[ "bots17_mix_str" ] ) )
		{
			if ( self.pers[ "bots17_mix_str" ] == level.bots17_mix_str )
			{
				return self.pers[ "bots17_diff" ];
			}
		}
	}

	// global difficulty, same as stock
	if ( !isdefined( level.bot_difficulty ) )
	{
		level.bot_difficulty = "normal";
		difficulty = getdvarintdefault( "bot_difficulty", 1 );

		if ( difficulty == 0 )
		{
			level.bot_difficulty = "easy";
		}
		else if ( difficulty == 1 )
		{
			level.bot_difficulty = "normal";
		}
		else if ( difficulty == 2 )
		{
			level.bot_difficulty = "hard";
		}
		else if ( difficulty == 3 )
		{
			level.bot_difficulty = "fu";
		}
	}

	return level.bot_difficulty;
}

bots17_on_connect()
{
	for ( ;; )
	{
		level waittill( "connected", player );

		if ( player istestclient() )
		{
			player bots17_assign_difficulty();
			player thread bots17_publish_slot();
		}
	}
}

/*
	Tell botskill.dll this bot's difficulty (dvar per entity number), and
	clear the slot when the bot leaves so the next client there is stock.
*/
bots17_publish_slot()
{
	slot = self getentitynumber();
	idx = -1;

	for ( i = 0; i < 4; i++ )
	{
		if ( self.pers[ "bots17_diff" ] == level.bots17_diff_names[ i ] )
		{
			idx = i;
		}
	}

	setdvar( "bots17_diff_" + slot, idx );

	self waittill( "disconnect" );
	setdvar( "bots17_diff_" + slot, -1 );
}

/*
	Gives this bot the difficulty that is furthest below its share of the mix.
	Kept in self.pers, so it survives rounds; re-dealt when the mix changes.
*/
bots17_assign_difficulty()
{
	if ( isdefined( self.pers[ "bots17_diff" ] ) && isdefined( self.pers[ "bots17_mix_str" ] ) && self.pers[ "bots17_mix_str" ] == level.bots17_mix_str )
	{
		return;
	}

	weights = level.bots17_mix;
	counts = [];

	for ( i = 0; i < 4; i++ )
	{
		counts[ i ] = 0;
	}

	total = 1;

	for ( p = 0; p < level.players.size; p++ )
	{
		other = level.players[ p ];

		if ( !isdefined( other ) || other == self || !isdefined( other.pers ) )
		{
			continue;
		}

		if ( !isdefined( other.pers[ "bots17_mix_str" ] ) || other.pers[ "bots17_mix_str" ] != level.bots17_mix_str )
		{
			continue;
		}

		for ( i = 0; i < 4; i++ )
		{
			if ( other.pers[ "bots17_diff" ] == level.bots17_diff_names[ i ] )
			{
				counts[ i ]++;
				total++;
			}
		}
	}

	sum = 0;

	for ( i = 0; i < 4; i++ )
	{
		sum += weights[ i ];
	}

	best = -1;
	best_score = -1000;

	for ( i = 0; i < 4; i++ )
	{
		if ( weights[ i ] <= 0 )
		{
			continue;
		}

		score = ( weights[ i ] * total * 1.0 / sum ) - counts[ i ];

		if ( best < 0 || score > best_score || ( score == best_score && cointoss() ) )
		{
			best = i;
			best_score = score;
		}
	}

	self.pers[ "bots17_diff" ] = level.bots17_diff_names[ best ];
	self.pers[ "bots17_mix_str" ] = level.bots17_mix_str;
	println( "bots17: " + self.name + " -> " + self.pers[ "bots17_diff" ] );
}
