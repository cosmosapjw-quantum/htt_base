import unittest

import numpy as np

try:
    from scripts.r149 import prepare_gaia_frame as prep
except ModuleNotFoundError as exc:
    if exc.name!='scripts':
        raise
    import prepare_gaia_frame as prep


class FrameInputTests(unittest.TestCase):
    def test_join_order_and_incomplete_reference(self):
        fid=np.array([9,3,7],dtype='int64')
        ids,ref=prep.selected_positions(fid,np.array([True,True,False]),
                                        np.array([7,9,3]),[7.,9.,3.],[2.,4.,6.])
        np.testing.assert_array_equal(ids,[3,9])
        np.testing.assert_array_equal(ref,[[3.,6.],[9.,4.]])
        with self.assertRaisesRegex(ValueError,'Missing'):
            prep.selected_positions(fid,np.array([True,True,False]),np.array([3,7]),[3.,7.],[6.,2.])
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            prep.selected_positions(fid,np.array([True,True,False]),np.array([3,3]),[3.,3.],[6.,6.])

    def test_source_covariance_shape_and_duplicate_joins(self):
        ids=np.array([42],dtype='int64')
        coord=np.array([[2.,0.]])
        row=(42,[2.,0.,.2,.1,-.3])
        np.testing.assert_allclose(prep.combine(ids,coord,[row])[0][0],row[1])
        with self.assertRaisesRegex(ValueError,'Missing'):
            prep.combine(ids,coord,[])
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            prep.combine(ids,coord,[row,row])
        with self.assertRaisesRegex(ValueError,'Out-of-range'):
            prep.combine(ids,coord,[(42,[2,0,.2,.1,1.1])])

    def test_votable_units_types_and_membership(self):
        fields=[('source_id','long',None),*zip(prep.COLUMNS,['double','double','float','float','float'],prep.UNITS)]
        fields=''.join('<FIELD name="%s" datatype="%s"%s/>'%(k,t,' unit="'+u+'"' if u else '') for k,t,u in fields)
        rows=''.join('<TR>'+''.join('<TD>'+str(x)+'</TD>' for x in [sid,17,22,.3,.4,.2])+'</TR>' for sid in [3,6])
        xml='<VOTABLE xmlns="example"><RESOURCE><TABLE>'+fields+'<DATA><TABLEDATA>'+rows+'</TABLEDATA></DATA></TABLE></RESOURCE></VOTABLE>'
        nr,sel=prep.selected_slice(xml.encode(),{6})
        self.assertEqual((nr,sel[0][0]),(2,6))
        self.assertEqual(sel[0][1][2],np.float32(.3))
        with self.assertRaisesRegex(ValueError,'Missing'):
            prep.selected_slice(xml.replace('ra_dec_corr','something_else').encode(),{6})
        with self.assertRaisesRegex(ValueError,'unit'):
            prep.selected_slice(xml.replace('unit="mas"','unit="deg"').encode(),{6})


if __name__=='__main__':
    unittest.main()
