/*
	give_weapon.gsc - give the host an MW3 port by number (personal local play).

	Console (host, private match; sv_cheats NOT needed):
	  set give_weapon 12      give MW3 weapon #12 (MP5), replaces the weapon in your hands
	  set give_weapon 38d     dual wield version (only #34-43: machine pistols / pistols)
	  set give_weapon next    next number after the last one given (49 -> 1)
	  set give_weapon prev    previous number
	  set give_weapon mw3_usp45_mp   full asset name also works (MW3 list only)
	  set give_weapon 12n     n = no silencer (plain gun); combine: 38dn
	Default (2026-12-02): the gun comes WITH a silencer ("+silencer") when the
	weapon supports it (getweaponsupportedattachments); otherwise plain.
	set give_weapon_sil 0 makes plain the default again (n then does nothing).
	Number list: _modtools/give_weapon_list.md (dual capable: #34-43).
	The weapon must be in the loaded mod (mp_mw3_weapons_lite has all 49);
	otherwise you get "not in this mod" and keep your current weapon.
*/

init()
{
	level.gw_names = [];
	level.gw_labels = [];
	gw_add( "mw3_acr_mp", "ACR 6.8" ); // 1
	gw_add( "mw3_m4_mp", "M4A1" ); // 2
	gw_add( "mw3_ak47_mp", "AK-47" ); // 3
	gw_add( "mw3_g36c_mp", "G36C" ); // 4
	gw_add( "mw3_cm901_mp", "CM901" ); // 5
	gw_add( "mw3_fad_mp", "FAD" ); // 6
	gw_add( "mw3_m16_mp", "M16A4" ); // 7
	gw_add( "mw3_scar_mp", "SCAR-L" ); // 8
	gw_add( "mw3_type95_mp", "Type 95" ); // 9
	gw_add( "mw3_mk14_mp", "MK14" ); // 10
	gw_add( "mp7mw3_mp", "MP7" ); // 11
	gw_add( "mp5mw3_mp", "MP5" ); // 12
	gw_add( "ump45mw3_mp", "UMP45" ); // 13
	gw_add( "pm9mw3_mp", "PM-9" ); // 14
	gw_add( "p90mw3_mp", "P90" ); // 15
	gw_add( "pp90m1mw3_mp", "PP90M1" ); // 16
	gw_add( "mw3_m60_mp", "M60E4" ); // 17
	gw_add( "mw3_mg36_mp", "MG36" ); // 18
	gw_add( "mw3_mk46_mp", "MK46" ); // 19
	gw_add( "mw3_pecheneg_mp", "PKP Pecheneg" ); // 20
	gw_add( "mw3_sa80_mp", "L86 LSW" ); // 21
	gw_add( "mw3_as50_mp", "AS50" ); // 22
	gw_add( "mw3_barrett_mp", "Barrett .50cal" ); // 23
	gw_add( "mw3_dragunov_mp", "Dragunov" ); // 24
	gw_add( "mw3_l96a1_mp", "L118A" ); // 25
	gw_add( "mw3_msr_mp", "MSR" ); // 26
	gw_add( "mw3_rsass_mp", "RSASS" ); // 27
	gw_add( "mw3_1887_mp", "Model 1887" ); // 28
	gw_add( "mw3_aa12_mp", "AA-12" ); // 29
	gw_add( "mw3_ksg_mp", "KSG 12" ); // 30
	gw_add( "mw3_spas12_mp", "SPAS-12" ); // 31
	gw_add( "mw3_striker_mp", "Striker" ); // 32
	gw_add( "mw3_usas12_mp", "USAS 12" ); // 33
	gw_add( "mw3_fmg9_mp", "FMG9" ); // 34
	gw_add( "mw3_g18_mp", "G18" ); // 35
	gw_add( "mw3_mp9_mp", "MP9" ); // 36
	gw_add( "mw3_skorpion_mp", "Skorpion" ); // 37
	gw_add( "mw3_44magnum_mp", ".44 Magnum" ); // 38
	gw_add( "mw3_deserteagle_mp", "Desert Eagle" ); // 39
	gw_add( "mw3_fnfiveseven_mp", "Five Seven" ); // 40
	gw_add( "mw3_mp412_mp", "MP412" ); // 41
	gw_add( "mw3_p99_mp", "P99" ); // 42
	gw_add( "mw3_usp45_mp", "USP .45" ); // 43
	gw_add( "smawmw3_mp", "SMAW" ); // 44
	gw_add( "rpgmw3_mp", "RPG-7" ); // 45
	gw_add( "m320mw3_mp", "M320 GLM" ); // 46
	gw_add( "javelinmw3_mp", "Javelin" ); // 47
	gw_add( "stingermw3_mp", "Stinger" ); // 48
	gw_add( "xm25mw3_mp", "XM25" ); // 49
	level.gw_last = 0;
	setdvar( "give_weapon", "" );
	level thread gw_watch();
}

gw_add( name, label )
{
	level.gw_names[ level.gw_names.size ] = name;
	level.gw_labels[ level.gw_labels.size ] = label;
}

gw_watch()
{
	level endon( "game_ended" );
	for ( ;; )
	{
		wait 0.1;
		v = tolower( getdvar( "give_weapon" ) );
		if ( v == "" )
			continue;
		setdvar( "give_weapon", "" );
		player = gw_host();
		if ( !isdefined( player ) )
			continue;
		player gw_handle( v );
	}
}

gw_host()
{
	foreach ( p in level.players )
	{
		if ( p ishost() )
			return p;
	}
	if ( level.players.size > 0 )
		return level.players[ 0 ];
	return undefined;
}

gw_handle( v )
{
	total = level.gw_names.size;
	dual = 0;
	plain = 0;
	num = 0;
	if ( getdvar( "give_weapon_sil" ) == "0" )
		plain = 1;
	if ( v.size > 1 && v[ v.size - 1 ] == "n" )
	{
		plain = 1;
		v = getsubstr( v, 0, v.size - 1 );
	}
	if ( v == "next" )
	{
		num = level.gw_last + 1;
		if ( num > total )
			num = 1;
	}
	else if ( v == "prev" )
	{
		num = level.gw_last - 1;
		if ( num < 1 )
			num = total;
	}
	else
	{
		for ( i = 0; i < total; i++ )
		{
			if ( level.gw_names[ i ] == v )
				num = i + 1;
		}
		if ( num == 0 )
		{
			s = v;
			if ( s.size > 1 && s[ s.size - 1 ] == "d" )
			{
				dual = 1;
				s = getsubstr( s, 0, s.size - 1 );
			}
			if ( gw_isdigits( s ) )
				num = int( s );
		}
	}
	if ( num < 1 || num > total )
	{
		self iprintln( "^1give_weapon: '" + v + "' is not 1-" + total + " / next / prev" );
		return;
	}
	name = level.gw_names[ num - 1 ];
	label = level.gw_labels[ num - 1 ];
	if ( dual )
	{
		if ( num < 34 || num > 43 )
		{
			self iprintln( "^3#" + num + " " + label + " has no dual wield, giving single" );
		}
		else
		{
			name = getsubstr( name, 0, name.size - 3 ) + "_dw_mp";
			label = label + " (dual)";
		}
	}
	level.gw_last = num;
	if ( !isalive( self ) )
	{
		self iprintln( "^1give_weapon: you are dead" );
		return;
	}
	self thread gw_give( num, name, label, plain );
}

gw_isdigits( s )
{
	if ( s.size == 0 )
		return 0;
	for ( i = 0; i < s.size; i++ )
	{
		c = s[ i ];
		if ( c != "0" && c != "1" && c != "2" && c != "3" && c != "4" && c != "5" && c != "6" && c != "7" && c != "8" && c != "9" )
			return 0;
	}
	return 1;
}

gw_give( num, name, label, plain )
{
	self endon( "disconnect" );
	self endon( "death" );
	old = self getcurrentweapon();
	self giveweapon( name );
	if ( !self hasweapon( name ) )
	{
		self iprintln( "^1#" + num + " " + label + " (" + name + ") is not in this mod" );
		return;
	}
	if ( !plain )
	{
		sil = gw_silencer_token( name );
		if ( isdefined( sil ) )
		{
			full = name + "+" + sil;
			self takeweapon( name );
			self giveweapon( full );
			if ( self hasweapon( full ) )
			{
				name = full;
				label = label + " + silencer";
			}
			else
			{
				self giveweapon( name );
				self iprintln( "^3" + full + " rejected, giving plain" );
			}
		}
		else
		{
			label = label + " (no silencer slot)";
		}
	}
	primaries = self getweaponslistprimaries();
	if ( primaries.size > 2 )
	{
		dropped = old;
		if ( !isdefined( dropped ) || dropped == "none" || dropped == name || !gw_inlist( primaries, dropped ) )
			dropped = gw_other( primaries, name );
		if ( isdefined( dropped ) )
			self takeweapon( dropped );
	}
	self givemaxammo( name );
	self switchtoweapon( name );
	self iprintln( "^2#" + num + " " + label + "  ^7" + name );
}

// returns the silencer attachment token the weapon supports, or undefined
gw_silencer_token( name )
{
	list = getweaponsupportedattachments( name );
	if ( !isdefined( list ) )
		return undefined;
	foreach ( a in list )
	{
		if ( a == "silencer" )
			return a;
	}
	foreach ( a in list )
	{
		if ( issubstr( a, "silencer" ) )
			return a;
	}
	return undefined;
}

gw_inlist( list, w )
{
	foreach ( x in list )
	{
		if ( x == w )
			return 1;
	}
	return 0;
}

gw_other( list, keep )
{
	foreach ( x in list )
	{
		if ( x != keep && !issubstr( x, "_lh_" ) )
			return x;
	}
	return undefined;
}
