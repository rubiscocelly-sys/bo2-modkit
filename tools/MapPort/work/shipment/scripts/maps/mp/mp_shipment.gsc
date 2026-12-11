// MapPort: Shipment (MW3) ported to BO2 MP. Map main script.

#include maps\mp\_utility;
#include common_scripts\utility;

main()
{
	maps\mp\_load::main(); // required for the map to load

	// minimap: material from mod.ff, corners are the two minimap_corner script_origins
	maps\mp\_compass::setupminimap( "compass_map_mp_shipment" );
	setdvar( "compassmaxrange", "1800" );

	// colour grade: vision/mp_shipment.vision (rawfile in mod.ff)
	visionsetnaked( "mp_shipment", 0 );

	// v0.6: collision scan disabled by default (set shp_colscan 1 to run)
	if ( getdvar( "shp_colscan" ) == "" )
		setdvar( "shp_colscan", "0" );
	if ( getdvarint( "shp_colscan" ) )
		level thread colscan();
}

// Player-hull traces on a 48 grid over the minimap square. For each cell: floor = trace down from
// z 700; head = trace up from ground level (z 196) to z 266. Cells where the up trace stops early
// (something solid within standing height above the yard ground) are written to games_mp.log as
// "SHPCOL x y floor head". Results are read offline against map_col.glb.
colscan()
{
	wait 3;
	logprint( "SHPCOL begin\n" );
	n = 0;
	hits = 0;
	for ( x = -1416; x <= 1368; x += 48 )
	{
		for ( y = -1344; y <= 1440; y += 48 )
		{
			down = playerphysicstrace( ( x, y, 700 ), ( x, y, -200 ) );
			up = playerphysicstrace( ( x, y, 196 ), ( x, y, 266 ) );
			if ( up[2] < 265 || down[2] < 150 || down[2] > 205 )
			{
				logprint( "SHPCOL " + x + " " + y + " " + int( down[2] ) + " " + int( up[2] ) + "\n" );
				hits++;
			}
			n++;
			if ( n % 100 == 0 )
				wait 0.05;
		}
	}
	logprint( "SHPCOL end cells " + n + " flagged " + hits + "\n" );
}
