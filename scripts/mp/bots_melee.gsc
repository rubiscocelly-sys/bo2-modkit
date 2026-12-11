/*
	bots_melee.gsc - melee trigger distance override for Bot Warfare.

	The stock maps\mp\bots\_bot_combat::bot_get_melee_range_sq() hardcodes the squared
	melee range per difficulty:
	    easy   -> 1600  (40 units)
	    normal -> 4900  (70 units)
	    hard   -> 4900  (70 units)
	    fu     -> 4900  (70 units)

	bot_MeleeDist, which bots.gsc sets to the same numbers, is never read by any script,
	so editing that dvar has no effect.

	This replaces the function: the recruit distance stays at 40 units, the other three
	drop to 55 units (55 * 55 = 3025).

	Difficulty comes from maps\mp\bots\_bot::bot_get_difficulty(), which bots_17.gsc
	already detours per bot, so a per-bot difficulty mix applies here as well.
*/

main()
{
	func = getfunction( "maps/mp/bots/_bot_combat", "bot_get_melee_range_sq" );

	if ( !isdefined( func ) )
	{
		println( "bots_melee: bot_get_melee_range_sq not found, override skipped" );
		return;
	}

	replacefunc( func, ::bots_melee_range_sq );
	println( "bots_melee: melee trigger 40 units (easy) / 55 units (normal, hard, fu)" );
}

bots_melee_range_sq()
{
	difficulty = maps\mp\bots\_bot::bot_get_difficulty();

	if ( isdefined( difficulty ) && difficulty == "easy" )
	{
		return 1600;
	}

	return 3025;
}
