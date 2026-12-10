
GME 205 Project: GNSSIR Processing

##commit logs
First commit: 
1. Created a constants.py for storing the constants needed for calculations like GPS time, speed of light, earth rotation speed.
2. Created signals.py for storing the GNSS signal definition (it uses the constant of lightspeed for computation of wavelengths).
3. Created arc.py for storing the satellite arc properties. (there are no qc and methods inside) imports #1 and #2 for these script.
4. Created qc_rules for setting a policy like a blue print which each reflector height retrieval should pass before getting marked as accepted. Implements 5 rules. Thresholds live here (and in config).
5. Created assessment.py for combining the rule outcomes with a trail for checking what rules i passed or failed.
6. Created result.py for simply showing the outcome. simple plain record. 
7. Updated ephemeris.py
8. Added sector.py for sector identification, like which sector is which (if land, water or not the AOI)
9. Updated arc_builder.py, added methods for creating satellite arc for processing.
10. Updated config.py for loading the settings before processing.
11. Pipeline.py simply process the one day of arc. 
12. Updated, records.py which contains the contract between the processing and storage for reporting. 
13. added report.py for the plot and summary
14. Added rinex.py for parsing rinex files
15. added station.py for station id and position of the site and converting of this to az/el for the gnssir computation
16. added store.py and run.py for tables and complete running for multiple days.
17. Updated records.py to create subset for columns accepted and rejected.
18. Updated run.py for the navigation parsing
19. Added header check for navigation files in ephemeris.py
20. Updated ephemeris on navigation file tracking and some changes on output file name.
21. MajorUpdate on rinex.py and signals.py for processing only rinex 3 files.(old version is for rinex2s)
22. MinorUpdate on plotting.

