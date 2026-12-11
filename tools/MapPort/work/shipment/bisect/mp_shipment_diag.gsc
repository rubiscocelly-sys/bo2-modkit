// MapPort: Shipment (MW3) ported to BO2 MP. Air-wall diagnostic build.

#include maps\mp\_utility;
#include common_scripts\utility;

main()
{
	maps\mp\_load::main();

	maps\mp\_compass::setupminimap( "compass_map_mp_shipment" );
	setdvar( "compassmaxrange", "1800" );

	visionsetnaked( "mp_shipment", 0 );

	level thread pos_hud();
}

// Print player origin and eye z every 0.5s; press Use (F) to mark into log and bold HUD.
pos_hud()
{
	level endon( "game_ended" );
	for ( ;; )
	{
		wait 0.5;
		foreach ( p in level.players )
		{
			if ( !isdefined( p ) || isai( p ) || !isalive( p ) )
				continue;
			o = p.origin;
			e = p geteye();
			msg = "POS " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " ez=" + int( e[2] ) + " h=" + int( e[2] - o[2] );
			p iprintln( msg );
			if ( p usebuttonpressed() )
			{
				p iprintlnbold( "MARK " + msg );
				logprint( "SHPMARK " + int( o[0] ) + " " + int( o[1] ) + " " + int( o[2] ) + " " + int( e[2] ) + "\n" );
			}
		}
	}
}
