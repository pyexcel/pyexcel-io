Common parameters
================================================================================


'library' option is added
--------------------------------------------------------------------------------

In order to have overlapping plugins co-exist, 'library' option is added to
get_data and save_data.


get_data only parameters
--------------------------------------------------------------------------------

keep_trailing_empty_cells
********************************************************************************

default: False

If turned on, the return data will contain trailing empty cells.


auto_detect_datetime
********************************************************************************

The datetime formats are:

#. %Y-%m-%d
#. %Y-%m-%d %H:%M:%S
#. %Y-%m-%d %H:%M:%S.%f

CSV values outside these formats remain text. For example,
``2014-12-25 11:11:11.123456+05:30`` keeps its UTC offset as part of the
original string. Extra fractional digits without a suffix are truncated
to microseconds.


csv only parameters
--------------------------------------------------------------------------------

pep_0515_off
********************************************************************************

This is related to `PEP 0515 <https://www.python.org/dev/peps/pep-0515/>`_, where
'_' in numeric values are considered legal in python 3.6. This behavior is
not consistent along with other python versions. PEP 0515 by default is suppressed.
And this flag allows you to turn it on in python 3.6.

With the default ``pep_0515_off=True``, numeric text containing underscores is
preserved as text, including signed numbers and underscores in fractional or
exponent parts. Set ``pep_0515_off=False`` to enable their numeric conversion.

