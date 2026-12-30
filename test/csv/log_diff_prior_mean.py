# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: University of Washington <https://www.washington.edu>
# SPDX-FileContributor: 2021-26 Bradley M. Bell
# ----------------------------------------------------------------------------
# Test for bugs in
#   https://github.com/bradbell/at_cascade/pull/38
#   https://github.com/bradbell/at_cascade/issues/40
#
import os
import sys
import time
import math
import shutil
# import at_cascade with a preference current directory version
current_directory = os.getcwd()
if os.path.isfile( current_directory + '/at_cascade/__init__.py' ) :
    sys.path.insert(0, current_directory)
import at_cascade
import dismod_at
# BEGIN_PYTHON
#
# csv_file
csv_file = dict()
#
# option_fit.csv
random_seed = str( int( time.time() ) )
csv_file['option_fit.csv'] = \
'''name,value
root_node_name,n0
ode_method,trapezoidal
no_ode_fit,false
refit_split,false
tolerance_fixed,1e-11
'''
#
# option_predict.csv
random_seed = str( int( time.time() ) )
csv_file['option_predict.csv'] = \
'''name,value
db2csv,true
plot,true
'''
#
# node.csv
csv_file['node.csv'] = \
'''node_name,parent_name
n0,
n1,n0
n2,n0
'''
#
# covariate.csv
csv_file['covariate.csv'] = \
'''node_name,sex,age,time,omega
n0,female,0.0,2000,0.02
n0,female,100.0,2000,0.02
n1,female,0.0,2000,0.02
n1,female,100.0,2000,0.02
n2,female,0.0,2000,0.02
n2,female,100.0,2000,0.02
n0,male,0.0,2000,0.02
n0,male,100.0,2000,0.02
n1,male,0.0,2000,0.02
n1,male,100.0,2000,0.02
n2,male,0.0,2000,0.02
n2,male,100.0,2000,0.02
'''
#
# fit_goal.csv
csv_file['fit_goal.csv'] = \
'''node_name
n1
n2
'''
#
# predict_integrand.csv
csv_file['predict_integrand.csv'] = \
'''integrand_name
'''
#
# prior.csv
# uniform_0_1:   uniform on [0, 1]
# gauss_0_1:     Guassian with mean 0, variance 1
# log_gauss_0_1: Ofset log Gaussian when the offset log has mean 0, variance 1
csv_file['prior.csv'] = \
'''name,lower,upper,mean,std,eta,density
uniform_0_1,0.0,1.0,0.1,,,uniform
gauss_0_1,,,0.0,1.0,,gaussian
log_gauss_0_1,,,0.0,1.0,1e-7,log_gaussian
'''
#
# parent_rate.csv
# Constrain iota at age 0 to 0.001.
# This tests that the mean of the n1, n2, dage and dtime priors correspond
# to the difference in the n0 fit even when age 0 is constrained.
csv_file['parent_rate.csv'] = \
'''rate_name,age,time,value_prior,dage_prior,dtime_prior,const_value
iota,0.0,0.0,,log_gauss_0_1,,0.001
iota,100.0,0.0,uniform_0_1,,,
'''
#
# child_rate.csv
csv_file['child_rate.csv'] = \
'''rate_name,value_prior
'''
#
# mulcov.csv
csv_file['mulcov.csv'] = \
'''covariate,type,effected,value_prior,const_value
'''
#
# data_in.csv
# For all n0, iota measured value 0.003 at age 100
# For n1, n2, iota measured value is 0.001 at age 0
#             (need this data so get fits for n1, n2)
header  = 'data_id,integrand_name,node_name,sex,age_lower,age_upper,'
header += 'time_lower,time_upper,meas_value,meas_std,hold_out,'
header += 'density_name,eta,nu'
csv_file['data_in.csv'] = header + \
'''
0,Sincidence,n0,both,100,100,2000,2000,0.003,1e-5,0,gaussian,,
1,Sincidence,n1,female,0,0,2000,2000,0.001,1e-0,0,gaussian,,
2,Sincidence,n1,male,0,0,2000,2000,0.001,1e-0,0,gaussian,,
3,Sincidence,n2,female,0,0,2000,2000,0.001,1e-0,0,gaussian,,
4,Sincidence,n2,male,0,0,2000,2000,0.001,1e-0,0,gaussian,,
'''
#
#
def check_node_fit(node_fit_dir) :
    database       = '{}/dismod.db'.format(node_fit_dir)
    dismod_at.db2csv_command(database)
    file_name      = '{}/variable.csv'.format(node_fit_dir)
    variable_table = at_cascade.csv.read_table(file_name)
    for row in variable_table :
        if row['rate'] == 'iota' :
            age       = float( row['age'] )
            fit_value = float( row['fit_value'] )
            if age == 0.0 :
                if abs( 1.0 - fit_value / 0.001 ) > 5e-2 :
                    msg = 'relative error = ' + str(1.0 - fit_value / 0.001 )
                    assert False, msg
            else :
                assert age == 100.00
                if abs( 1.0 - fit_value / 0.003 ) > 5e-2 :
                    msg = 'relative error = ' + str(1.0 - fit_value / 0.003 )
                    assert False, msg
#
def main() :
    #
    # fit_dir
    fit_dir = 'build/test/csv'
    at_cascade.empty_directory(fit_dir)
    #
    # write csv files
    for name in csv_file :
        file_name = f'{fit_dir}/{name}'
        file_ptr  = open(file_name, 'w')
        file_ptr.write( csv_file[name] )
        file_ptr.close()
    #
    # csv.fit, db2csv
    at_cascade.csv.fit(fit_dir)
    #
    # db2csv
    database = '{}/n0/dismod.db'.format(fit_dir)
    dismod_at.db2csv_command(database)
    for node in [ 'n1', 'n2' ] :
        for sex in [ 'female', 'male' ] :
            node_fit_dir = '{}/n0/{}/{}'.format(fit_dir, sex, node)
            check_node_fit(node_fit_dir)
#
if __name__ == '__main__' :
    main()
    print('log_diff_prior_mean.py: OK')
# END_PYTHON
