/*
	hud_toggle.gsc - hide / show the whole in-game HUD from the console (personal local play).

	Console:
	  set hud_off 1     hide the HUD (health, ammo, score, minimap, killfeed ...)
	  set hud_off 0     show it again
	Sets the same ui visibility flag the game uses itself (hud_visible, e.g. tabun gas / cutscenes),
	for every human player. It is re-applied every 0.25 s because spawning resets it.
*/

init()
{
	setdvar( "hud_off", "0" );
	level thread ht_watch();
}

ht_watch()
{
	level endon( "game_ended" );
	last = "0";
	for ( ;; )
	{
		wait 0.25;
		v = getdvar( "hud_off" );
		if ( v != last )
			iprintln( "hud_off = " + v );
		if ( v == "1" )
		{
			foreach ( p in level.players )
			{
				if ( isdefined( p ) && !isai( p ) )
					p setclientuivisibilityflag( "hud_visible", 0 );
			}
		}
		else if ( last == "1" )
		{
			foreach ( p in level.players )
			{
				if ( isdefined( p ) && !isai( p ) )
					p setclientuivisibilityflag( "hud_visible", 1 );
			}
		}
		last = v;
	}
}
