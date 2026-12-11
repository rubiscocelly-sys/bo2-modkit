/*
	bots_dummy.gsc - AI-less "dummy" bots for model / skin testing (personal local play).

	Console commands (type in the in-game console, host only).
	Full documentation: _modtools/dummy_commands.md
	  set dummy_lineup 1|2       add 5 dummies (1 = allies, 2 = axis, other = dummy_team), line them up
	  set dummy_lineup_weapons "hk416_mp mp7_mp mk48_mp 870mcs_mp ballista_mp"
	  set dummy_units "ar smg lmg"  one dummy per unit class (ar smg lmg snp sho)
	  set dummy_add 3            add 3 dummies (team from dummy_team)
	  set dummy_team axis        team for new dummies: autoassign | allies | axis
	  set dummy_bring 1          line all dummies up in front of you, facing you
	  set dummy_stance crouch    stand | crouch | prone (applies to all dummies)
	  set dummy_god 0            1 = dummies cannot be killed (default 1)
	  set dummy_weapon an94_mp   spawn a dummy holding that weapon in front of you
	  set dummy_kick 1           kick all dummies
	  set dummy_list 1           print dummies to the console

	How the AI is removed:
	  The stock AI loop maps\mp\bots\_bot::bot_main() is replaced. Dummies get a
	  tiny loop (respawn after death) instead; every other bot still runs the
	  stock bot_main (via disabledetouronce). Dummies also get allowattack(0) and
	  a zero movement override.

	How the body model follows the weapon:
	  Stock maps\mp\teams\_teams::set_player_model( team, weapon ) picks the
	  bodytype from the primary weapon class (sniper -> rifle, cqb -> spread,
	  lmg -> mg, smg -> smg, everything else -> default), then calls
	  game["set_player_model"][team][bodytype]. Right after a dummy gets its
	  forced weapon that function is called again, so the class model (including
	  CharForge's per-class replacements) matches the weapon the dummy holds.
	  Bot Warfare's classWatch may re-pick a random class later, which resets the
	  loadout and the model; the dummy loop watches self.class and re-applies.

	Weapon names:
	  The mod list shows mod names ("mp_acr_mw3"), giveweapon needs the asset
	  name ("acr_mp"). dummy_weapon / dummy_lineup_weapons accept the asset name,
	  the bare gun name ("acr") and the WeaponForge mod name. MW3 ports:
	  mp_acr_mw3 -> acr_mp, mp_mp7_mw3 -> mp7mw3_mp, mp_mp5_mw3 -> mp5mw3_mp,
	  mp_ump45_mw3 -> ump45mw3_mp, mp_m320_mw3 -> m320mw3_mp,
	  mp_smaw_mw3 -> smawmw3_mp, mp_rpg_mw3 -> rpgmw3_mp.

	Living alongside the other bot systems:
	  - stock bot_count_bots / bot_comp_stomp_remove are replaced so lobby bots
	    neither count nor kick dummies;
	  - while dummies exist, Bot Warfare auto-fill and team balancing are turned
	    off (fill would count dummies). map_restart after "dummy_kick" restores
	    the bots_17 settings.

	Requires Bot Warfare (bots.gsc) for team / class selection of added bots.
*/

#include common_scripts\utility;
#include maps\mp\_utility;

main()
{
	bots_dummy_dvar_default( "dummy_add", "0" );
	bots_dummy_dvar_default( "dummy_team", "autoassign" );
	bots_dummy_dvar_default( "dummy_bring", "0" );
	bots_dummy_dvar_default( "dummy_stance", "stand" );
	bots_dummy_dvar_default( "dummy_god", "1" );
	bots_dummy_dvar_default( "dummy_weapon", "" );
	bots_dummy_dvar_default( "dummy_kick", "0" );
	bots_dummy_dvar_default( "dummy_list", "0" );
	bots_dummy_dvar_default( "dummy_count", "0" );
	bots_dummy_dvar_default( "dummy_lineup", "0" );
	// assault rifle, SMG, LMG, shotgun, sniper
	bots_dummy_dvar_default( "dummy_lineup_weapons", "hk416_mp mp7_mp mk48_mp 870mcs_mp ballista_mp" );
	// unit list for dummy_units: ar smg lmg snp sho
	bots_dummy_dvar_default( "dummy_units", "" );

	// dummies survive map changes as clients; keep Bot Warfare fill off for them
	if ( getdvarint( "dummy_count" ) > 0 )
	{
		bots_dummy_disable_fill();
	}

	level.bots_dummy_bot_main = getfunction( "maps/mp/bots/_bot", "bot_main" );

	if ( isdefined( level.bots_dummy_bot_main ) )
	{
		replacefunc( level.bots_dummy_bot_main, ::bots_dummy_bot_main );
	}
	else
	{
		println( "bots_dummy: maps/mp/bots/_bot::bot_main not found, dummies will keep their AI" );
	}

	func = getfunction( "maps/mp/bots/_bot", "bot_count_bots" );

	if ( isdefined( func ) )
	{
		replacefunc( func, ::bots_dummy_count_bots );
	}

	func = getfunction( "maps/mp/bots/_bot", "bot_comp_stomp_remove" );

	if ( isdefined( func ) )
	{
		replacefunc( func, ::bots_dummy_comp_stomp_remove );
	}
}

init()
{
	level thread bots_dummy_command_loop();
}

bots_dummy_dvar_default( name, value )
{
	if ( getdvar( name ) == "" )
	{
		setdvar( name, value );
	}
}

is_dummy()
{
	return isdefined( self ) && isplayer( self ) && isdefined( self.pers ) && isdefined( self.pers[ "bots_dummy" ] ) && self.pers[ "bots_dummy" ];
}

bots_dummy_disable_fill()
{
	setdvar( "bots_manage_fill", 0 );
	setdvar( "bots_manage_fill_kick", 0 );
	setdvar( "bots_team_force", 0 );
}

/*
	Replacements for stock functions
*/
bots_dummy_bot_main()
{
	if ( self is_dummy() )
	{
		self thread bots_dummy_life();
		return;
	}

	disabledetouronce( level.bots_dummy_bot_main );
	self [[ level.bots_dummy_bot_main ]]();
}

bots_dummy_count_bots( team )
{
	players = get_players();
	count = 0;

	foreach ( player in players )
	{
		if ( !player maps\mp\_utility::is_bot() || player is_dummy() )
		{
			continue;
		}

		if ( isdefined( team ) )
		{
			if ( isdefined( player.team ) && player.team == team )
			{
				count++;
			}

			continue;
		}

		count++;
	}

	return count;
}

bots_dummy_comp_stomp_remove( team )
{
	players = get_players();
	bots = [];
	remove = undefined;

	foreach ( player in players )
	{
		if ( !isdefined( player.team ) || player is_dummy() )
		{
			continue;
		}

		if ( player maps\mp\_utility::is_bot() )
		{
			if ( level.teambased )
			{
				if ( player.team == team )
				{
					bots[ bots.size ] = player;
				}

				continue;
			}

			bots[ bots.size ] = player;
		}
	}

	if ( !bots.size )
	{
		return;
	}

	foreach ( bot in bots )
	{
		if ( !bot maps\mp\bots\_bot_combat::bot_has_enemy() )
		{
			remove = bot;
			break;
		}
	}

	if ( !isdefined( remove ) )
	{
		remove = random( bots );
	}

	remove botleavegame();
}

/*
	Per-dummy behaviour (runs instead of the stock AI loop, once per spawn)
*/
bots_dummy_life()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );

	// Bot Warfare clears overrides on "spawned_player"; apply ours afterwards
	waittillframeend;
	wait 0.05;

	self allowattack( 0 );
	self pressads( 0 );
	self botmovementoverride( 0, 0 );

	// weapon forced on this dummy (dummy_lineup / dummy_units / dummy_weapon)
	weapon = "";

	if ( isdefined( self.pers[ "bots_dummy_weapon" ] ) )
	{
		weapon = self.pers[ "bots_dummy_weapon" ];
	}

	if ( weapon != "" )
	{
		self bots_dummy_equip( weapon );
	}

	if ( isdefined( self.pers[ "bots_dummy_spot" ] ) )
	{
		self bots_dummy_place( self.pers[ "bots_dummy_spot" ], self.pers[ "bots_dummy_angles" ] );
	}

	self thread bots_dummy_respawn_watch();

	// Bot Warfare's classWatch can pick a random class after the spawn; a class
	// change re-runs giveloadout, which takes our weapon away and resets the body
	// model, so re-apply both whenever self.class changes
	lastclass = self.class;
	mismatch = 0;

	for ( ;; )
	{
		if ( getdvarint( "dummy_god" ) )
		{
			self enableinvulnerability();
		}
		else
		{
			self disableinvulnerability();
		}

		stance = getdvar( "dummy_stance" );

		if ( stance == "stand" || stance == "crouch" || stance == "prone" )
		{
			if ( self getstance() != stance )
			{
				self setstance( stance );
			}
		}

		self allowattack( 0 );

		if ( isdefined( self.class ) && self.class != lastclass )
		{
			lastclass = self.class;
			mismatch = 0;

			if ( weapon != "" )
			{
				self bots_dummy_equip( weapon );
			}
		}
		else if ( weapon != "" && isalive( self ) && mismatch < 2 )
		{
			// a class re-pick that keeps the same class name still rebuilds the
			// loadout, so also repair when the forced weapon went missing
			if ( self getcurrentweapon() != weapon )
			{
				mismatch++;
				self bots_dummy_equip( weapon );
			}
		}

		wait 0.5;
	}
}

/*
	Give the dummy its weapon and make the body model follow that weapon's class
*/
bots_dummy_equip( weapon )
{
	self takeallweapons();
	self giveweapon( weapon );
	self givemaxammo( weapon );
	self switchtoweapon( weapon );
	self setspawnweapon( weapon );

	// stock rule: primary weapon class -> bodytype; CharForge (when installed)
	// replaces this function and swaps in its per-class model
	if ( isdefined( self.team ) )
	{
		self maps\mp\teams\_teams::set_player_model( self.team, weapon );
	}
}

// after death, keep pressing use so the dummy skips the killcam and respawns
bots_dummy_respawn_watch()
{
	self endon( "disconnect" );
	self notify( "bots_dummy_respawn_watch" );
	self endon( "bots_dummy_respawn_watch" );

	self waittill( "death" );
	self endon( "spawned_player" );

	wait 1;

	for ( ;; )
	{
		self pressusebutton( 0.1 );
		wait 0.5;
	}
}

bots_dummy_place( origin, angles )
{
	self setorigin( origin );
	self setplayerangles( angles );
}

/*
	Console commands (dvar polling)
*/
bots_dummy_command_loop()
{
	level endon( "game_ended" );
	ticks = 0;

	for ( ;; )
	{
		wait 0.25;

		// keep dummy_count honest (dummies may be gone after a map change)
		ticks++;

		if ( ticks % 20 == 0 )
		{
			bots_dummy_update_count();
		}

		n = getdvarint( "dummy_add" );

		if ( n > 0 )
		{
			setdvar( "dummy_add", 0 );
			level thread bots_dummy_add( n );
		}

		lineup = getdvarint( "dummy_lineup" );

		if ( lineup )
		{
			setdvar( "dummy_lineup", 0 );
			level thread bots_dummy_lineup( lineup );
		}

		list = getdvar( "dummy_units" );

		if ( list != "" )
		{
			setdvar( "dummy_units", "" );
			level thread bots_dummy_units( list );
		}

		weapon = getdvar( "dummy_weapon" );

		if ( weapon != "" )
		{
			setdvar( "dummy_weapon", "" );
			level thread bots_dummy_spawn_weapon( weapon );
		}

		if ( getdvarint( "dummy_kick" ) )
		{
			setdvar( "dummy_kick", 0 );
			bots_dummy_kick_all();
		}

		if ( getdvarint( "dummy_bring" ) )
		{
			setdvar( "dummy_bring", 0 );
			bots_dummy_bring();
		}

		if ( getdvarint( "dummy_list" ) )
		{
			setdvar( "dummy_list", 0 );
			bots_dummy_list();
		}
	}
}

bots_dummy_get_all()
{
	out = [];

	foreach ( player in level.players )
	{
		if ( player is_dummy() )
		{
			out[ out.size ] = player;
		}
	}

	return out;
}

bots_dummy_update_count()
{
	setdvar( "dummy_count", bots_dummy_get_all().size );
}

/*
	Add one dummy with an optional forced weapon, unit label and team
	(weapon / unit may be "" for "keep the Bot Warfare class weapon";
	team may be undefined or "" to fall back to the dummy_team dvar)
*/
bots_dummy_spawn_one( weapon, unit, team )
{
	bot = addtestclient();

	if ( !isdefined( bot ) )
	{
		return undefined;
	}

	bot.pers[ "bots_dummy" ] = true;
	weapon = bots_dummy_resolve_weapon( weapon );

	if ( weapon != "" )
	{
		bot.pers[ "bots_dummy_weapon" ] = weapon;
	}

	if ( unit != "" )
	{
		bot.pers[ "bots_dummy_unit" ] = unit;
	}

	if ( !isdefined( team ) || team == "" )
	{
		team = getdvar( "dummy_team" );
	}

	bot thread bots_dummy_set_team( team );
	return bot;
}

bots_dummy_wait_alive( added )
{
	for ( t = 0; t < 30; t++ )
	{
		alive = 0;

		foreach ( bot in added )
		{
			if ( isdefined( bot ) && isalive( bot ) )
			{
				alive++;
			}
		}

		if ( alive >= added.size )
		{
			return;
		}

		wait 0.5;
	}
}

bots_dummy_add( n )
{
	bots_dummy_disable_fill();

	for ( i = 0; i < n; i++ )
	{
		bot = bots_dummy_spawn_one( "", "" );

		if ( !isdefined( bot ) )
		{
			iprintln( "^1dummy: no free client slot (18 max) - lower the lobby bot count or kick bots" );
			break;
		}

		wait 0.5;
	}

	wait 1;
	bots_dummy_update_count();
	iprintln( "dummy: " + getdvar( "dummy_count" ) + " dummies in game" );
}

/*
	dummy_lineup: one dummy per weapon in dummy_lineup_weapons,
	then line them up in front of the host once they have spawned.
	mode: 1 = allies, 2 = axis, other non-zero = keep dummy_team behavior.
*/
bots_dummy_lineup( mode )
{
	level endon( "game_ended" );

	team = "";

	if ( isdefined( mode ) && ( mode == 1 || mode == 2 ) )
	{
		if ( !level.teambased )
		{
			iprintln( "dummy: non-team mode, team parameter ignored" );
		}
		else if ( mode == 1 )
		{
			team = "allies";
		}
		else
		{
			team = "axis";
		}
	}

	bots_dummy_disable_fill();
	weapons = strtok( getdvar( "dummy_lineup_weapons" ), " ,;" );
	added = [];

	for ( i = 0; i < weapons.size; i++ )
	{
		bot = bots_dummy_spawn_one( weapons[ i ], "", team );

		if ( !isdefined( bot ) )
		{
			iprintln( "^1dummy: no free client slot (18 max) - lower the lobby bot count or kick bots" );
			break;
		}

		added[ added.size ] = bot;
		wait 0.5;
	}

	// wait (max 15 s) until every new dummy is alive, then bring them all
	bots_dummy_wait_alive( added );
	wait 0.5;
	bots_dummy_update_count();
	bots_dummy_bring();
	team_tag = "";

	if ( team != "" )
	{
		team_tag = " [" + team + "]";
	}

	iprintln( "dummy: lineup " + added.size + " dummies" + team_tag + " (" + getdvar( "dummy_lineup_weapons" ) + ")" );
}

/*
	dummy_units: "ar smg lmg snp sho" -> one dummy per unit, holding a weapon of
	that unit's class so the body model matches (see bots_dummy_equip)
*/
bots_dummy_units( list )
{
	level endon( "game_ended" );

	bots_dummy_disable_fill();
	units = strtok( list, " ,;/" );
	added = [];

	for ( i = 0; i < units.size; i++ )
	{
		weapon = bots_dummy_unit_weapon( units[ i ] );

		if ( weapon == "" )
		{
			iprintln( "^1dummy: unknown unit '" + units[ i ] + "' (use ar smg lmg snp sho)" );
			continue;
		}

		bot = bots_dummy_spawn_one( weapon, units[ i ] );

		if ( !isdefined( bot ) )
		{
			iprintln( "^1dummy: no free client slot (18 max) - lower the lobby bot count or kick bots" );
			break;
		}

		added[ added.size ] = bot;
		wait 0.5;
	}

	bots_dummy_wait_alive( added );
	wait 0.5;
	bots_dummy_update_count();
	bots_dummy_bring();
	iprintln( "dummy: units " + added.size + " dummies (" + list + ")" );
}

// unit name -> representative weapon of that class (drives the stock bodytype)
bots_dummy_unit_weapon( unit )
{
	if ( unit == "ar" || unit == "assault" )
	{
		return "hk416_mp";
	}

	if ( unit == "smg" )
	{
		return "mp7_mp";
	}

	if ( unit == "lmg" )
	{
		return "mk48_mp";
	}

	if ( unit == "snp" || unit == "sniper" || unit == "rifle" )
	{
		return "ballista_mp";
	}

	if ( unit == "sho" || unit == "shotgun" || unit == "cqb" )
	{
		return "870mcs_mp";
	}

	return "";
}

bots_dummy_set_team( team )
{
	self endon( "disconnect" );

	if ( !level.teambased || ( team != "allies" && team != "axis" ) )
	{
		return;
	}

	// Bot Warfare picks "autoassign" first; move the dummy once it has a team
	for ( i = 0; i < 100; i++ )
	{
		if ( isdefined( self.team ) && ( self.team == "allies" || self.team == "axis" ) )
		{
			break;
		}

		wait 0.1;
	}

	if ( isdefined( self.team ) && self.team != team && isdefined( level.teammenu ) )
	{
		self thread [[ level.teammenu ]]( team );
	}
}

bots_dummy_kick_all()
{
	dummies = bots_dummy_get_all();

	foreach ( d in dummies )
	{
		kick( d getentitynumber() );
	}

	setdvar( "dummy_count", 0 );
	iprintln( "dummy: kicked " + dummies.size + " dummies (map_restart restores normal bot fill)" );
}

bots_dummy_bring()
{
	if ( !bots_dummy_place_row() )
	{
		return;
	}

	iprintln( "dummy: brought " + bots_dummy_get_all().size + " dummies (they respawn at the same spot)" );
}

// line every dummy up in front of the host, evenly spaced, facing the host
bots_dummy_place_row()
{
	host = gethostplayer();

	if ( !isdefined( host ) || !isalive( host ) )
	{
		iprintln( "^1dummy: host must be alive to bring dummies" );
		return false;
	}

	dummies = bots_dummy_get_all();

	if ( !dummies.size )
	{
		iprintln( "dummy: no dummies, use: set dummy_add 3" );
		return false;
	}

	view = host getplayerangles();
	forward = anglestoforward( ( 0, view[ 1 ], 0 ) );
	right = anglestoright( ( 0, view[ 1 ], 0 ) );
	spacing = 48;
	start = 0 - ( dummies.size - 1 ) * spacing / 2;

	for ( i = 0; i < dummies.size; i++ )
	{
		pos = host.origin + vectorscale( forward, 160 ) + vectorscale( right, start + i * spacing );
		trace = bullettrace( pos + ( 0, 0, 64 ), pos - ( 0, 0, 256 ), 0, dummies[ i ] );
		pos = trace[ "position" ];
		face = vectortoangles( host.origin - pos );
		angles = ( 0, face[ 1 ], 0 );

		dummies[ i ].pers[ "bots_dummy_spot" ] = pos;
		dummies[ i ].pers[ "bots_dummy_angles" ] = angles;

		if ( isalive( dummies[ i ] ) )
		{
			dummies[ i ] bots_dummy_place( pos, angles );
		}
	}

	return true;
}

/*
	dummy_weapon: spawn one dummy holding <weapon> right in front of the host.
	Accepts the weapon asset name, the bare gun name or the WeaponForge mod name
	(see bots_dummy_resolve_weapon).
*/
bots_dummy_spawn_weapon( name )
{
	level endon( "game_ended" );
	host = gethostplayer();

	if ( !isdefined( host ) || !isalive( host ) )
	{
		iprintln( "^1dummy: host must be alive to spawn a dummy" );
		return;
	}

	weapon = bots_dummy_resolve_weapon( name );

	if ( weapon == "" )
	{
		iprintln( "^1dummy: use set dummy_weapon <weapon>, e.g. hk416_mp" );
		return;
	}

	bots_dummy_disable_fill();
	bot = bots_dummy_spawn_one( weapon, "" );

	if ( !isdefined( bot ) )
	{
		iprintln( "^1dummy: no free client slot (18 max) - lower the lobby bot count or kick bots" );
		return;
	}

	// wait (max 10 s) for the new client, then put it into the front row
	for ( t = 0; t < 40 && !isalive( bot ); t++ )
	{
		wait 0.25;
	}

	bots_dummy_place_row();
	bots_dummy_update_count();

	if ( !bots_dummy_has_weapon( bot, weapon ) )
	{
		// a class re-pick right after the spawn can strip the weapon; re-apply once
		bot bots_dummy_equip( weapon );
		wait 0.5;
	}

	if ( !bots_dummy_has_weapon( bot, weapon ) )
	{
		current = "none";

		if ( isalive( bot ) )
		{
			holding = bot getcurrentweapon();

			if ( isdefined( holding ) )
			{
				current = holding;
			}
		}

		iprintln( "^1dummy: '" + name + "' did not equip (tried '" + weapon + "', holding '" + current + "')" );
		println( "dummy: did not equip name=" + name + " weapon=" + weapon + " current=" + current );
		println( "dummy: custom MW3 guns are acr_mp mp7mw3_mp mp5mw3_mp ump45mw3_mp m320mw3_mp smawmw3_mp rpgmw3_mp" );
		return;
	}

	iprintln( "dummy: spawned a dummy with " + weapon + " in front of you" );
}

// true when the dummy ends up holding the weapon (catches a bad asset name)
bots_dummy_has_weapon( player, weapon )
{
	for ( i = 0; i < 8; i++ )
	{
		if ( !isalive( player ) )
		{
			return false;
		}

		current = player getcurrentweapon();

		if ( isdefined( current ) )
		{
			if ( current == weapon )
			{
				return true;
			}

			// the engine may report "weapon+attachment" - compare the base name
			if ( issubstr( current, "+" ) && strtok( current, "+" )[ 0 ] == weapon )
			{
				return true;
			}
		}

		wait 0.25;
	}

	return false;
}

/*
	Turn what the player typed into a weapon asset name.

	dummy_weapon used to be given the mod name straight from the WeaponForge list
	("mp_acr_mw3"), which is not a weapon asset ("acr_mp"), so the dummy ended up
	empty-handed. Accept the mod name, the bare gun name and the asset name.
*/
bots_dummy_resolve_weapon( name )
{
	if ( !isdefined( name ) )
	{
		return "";
	}

	name = tolower( name );

	if ( name == "" )
	{
		return "";
	}

	// no underscore: bare gun name, hk416 -> hk416_mp
	if ( !issubstr( name, "_" ) )
	{
		return name + "_mp";
	}

	tokens = strtok( name, "_" );
	n = tokens.size;

	if ( n < 1 )
	{
		return "";
	}

	// WeaponForge mod name: mp_<gun>_mw3 -> <gun>mw3_mp (the ACR kept acr_mp)
	if ( n >= 3 && tokens[ 0 ] == "mp" && tokens[ n - 1 ] == "mw3" )
	{
		gun = tokens[ 1 ];

		if ( gun == "acr" )
		{
			return "acr_mp";
		}

		return gun + "mw3_mp";
	}

	// already an asset name: acr_mp / mp5mw3_mp / hk416_mp
	if ( tokens[ n - 1 ] == "mp" )
	{
		return name;
	}

	// short form of a mod name: mp_mp7 -> mp7_mp
	if ( n == 2 && tokens[ 0 ] == "mp" )
	{
		return tokens[ 1 ] + "_mp";
	}

	// bare gun name with underscores
	return name + "_mp";
}

bots_dummy_list()
{
	dummies = bots_dummy_get_all();
	println( "dummy: " + dummies.size + " dummies" );

	foreach ( d in dummies )
	{
		team = "none";

		if ( isdefined( d.team ) )
		{
			team = d.team;
		}

		weapon = "";

		if ( isdefined( d.pers[ "bots_dummy_weapon" ] ) )
		{
			weapon = d.pers[ "bots_dummy_weapon" ];
		}

		unit = "";

		if ( isdefined( d.pers[ "bots_dummy_unit" ] ) )
		{
			unit = d.pers[ "bots_dummy_unit" ];
		}

		println( "  " + d.name + "  team=" + team + "  alive=" + isalive( d ) + "  weapon=" + weapon + "  unit=" + unit );
	}

	iprintln( "dummy: " + dummies.size + " dummies (details in console)" );
}
