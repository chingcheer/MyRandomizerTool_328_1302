import maya.cmds as cmds
import random
from PySide2 import QtWidgets, QtCore, QtGui
from maya.app.general.mayaMixin import MayaQWidgetBaseMixin

RANDOMIZER_TOOL_INSTANCE = None

class RandomizerToolWindow(MayaQWidgetBaseMixin, QtWidgets.QDialog):
    def __init__(self, parent=None):
        super(RandomizerToolWindow, self).__init__(parent)
        self.setWindowTitle("MyRandomizerTool")
        self.setMinimumWidth(350)
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowStaysOnTopHint)
        self.ui_elements = {}
        self.create_ui()
        self.create_connections()
        
    def create_ui(self):
        self.main_layout = QtWidgets.QVBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)

        # --- Transform sections ---
        self.ui_elements['translate'] = self._create_transform_group("Translate")
        self.ui_elements['rotate'] = self._create_transform_group("Rotate")
        self.ui_elements['scale'] = self._create_transform_group("Scale")

        self.randomize_btn = QtWidgets.QPushButton("Randomize Selected")
        self.randomize_btn.setFixedHeight(40)

        self.main_layout.addWidget(self.ui_elements['translate']['group_box'])
        self.main_layout.addWidget(self.ui_elements['rotate']['group_box'])
        self.main_layout.addWidget(self.ui_elements['scale']['group_box'])
        self.main_layout.addStretch()
        self.main_layout.addWidget(self.randomize_btn)

    def _create_transform_group(self, name):
        group_box = QtWidgets.QGroupBox()
        group_layout = QtWidgets.QVBoxLayout(group_box)

        main_checkbox = QtWidgets.QCheckBox(name)
        fields_widget = QtWidgets.QWidget()
        fields_layout = QtWidgets.QGridLayout(fields_widget)
        fields_layout.setContentsMargins(20, 5, 5, 5)
        axes = ["X", "Y", "Z"]
        spin_boxes = {}

        fields_layout.addWidget(QtWidgets.QLabel("<b>Min</b>"), 0, 1)
        fields_layout.addWidget(QtWidgets.QLabel("<b>Max</b>"), 0, 3)

        for i, axis in enumerate(axes):
            fields_layout.addWidget(QtWidgets.QLabel(axis), i + 1, 0)
            min_spin = QtWidgets.QDoubleSpinBox(); min_spin.setDecimals(3)
            max_spin = QtWidgets.QDoubleSpinBox(); max_spin.setDecimals(3)
            if name == "Scale":
                min_spin.setRange(0.001, 99999); max_spin.setRange(0.001, 99999)
                min_spin.setValue(0.8); max_spin.setValue(1.2)
            else:
                min_spin.setRange(-99999, 99999); max_spin.setRange(-99999, 99999)
                min_spin.setValue(0.0); max_spin.setValue(0.0)

            fields_layout.addWidget(min_spin, i + 1, 1)
            spin_boxes[f'min_{axis.lower()}'] = min_spin
            separator = QtWidgets.QFrame()
            separator.setFrameShape(QtWidgets.QFrame.VLine)
            separator.setFrameShadow(QtWidgets.QFrame.Sunken)
            fields_layout.addWidget(separator, i + 1, 2)
            fields_layout.addWidget(max_spin, i + 1, 3)
            spin_boxes[f'max_{axis.lower()}'] = max_spin

        group_layout.addWidget(main_checkbox)
        group_layout.addWidget(fields_widget)
        fields_widget.setVisible(False)
        return {
            'group_box': group_box,
            'checkbox': main_checkbox,
            'fields_widget': fields_widget,
            'spin_boxes': spin_boxes
        }

    def create_connections(self):
        self.ui_elements['translate']['checkbox'].toggled.connect(self.ui_elements['translate']['fields_widget'].setVisible)
        self.ui_elements['rotate']['checkbox'].toggled.connect(self.ui_elements['rotate']['fields_widget'].setVisible)
        self.ui_elements['scale']['checkbox'].toggled.connect(self.ui_elements['scale']['fields_widget'].setVisible)
        self.randomize_btn.clicked.connect(self._on_scatter_and_randomize_clicked)
        
    def _on_scatter_and_randomize_clicked(self):
        selection = cmds.ls(sl=True)
        if len(selection) < 2:
            cmds.warning("Please select source objects first, then the target surface last.")
            return

        target_surface = selection[-1]
        objects_to_scatter = selection[:-1]

        try:
            shape_nodes = cmds.listRelatives(target_surface, shapes=True, noIntermediate=True)
            if not shape_nodes or cmds.nodeType(shape_nodes[0]) != 'mesh':
                cmds.warning(f"The last selected object '{target_surface}' is not a valid mesh surface.")
                return
            shape_name = shape_nodes[0]
        except (TypeError, IndexError):
            cmds.warning(f"Could not verify '{target_surface}'. Please select a polygon mesh last.")
            return

        cmds.undoInfo(openChunk=True)
        try:
            for obj in objects_to_scatter:
                temp_locator = None
                try:
                    temp_locator = cmds.spaceLocator(name=f"temp_scatter_loc_#")[0]
                    geom_constraint = cmds.geometryConstraint(target_surface, temp_locator)[0]


                    u_attr_name = f"{geom_constraint}.{shape_name}U0"
                    v_attr_name = f"{geom_constraint}.{shape_name}V0"

                    if cmds.objExists(u_attr_name) and cmds.objExists(v_attr_name):
                        cmds.setAttr(u_attr_name, random.uniform(0, 1))
                        cmds.setAttr(v_attr_name, random.uniform(0, 1))
                    else:
                        cmds.warning(f"Could not find U/V attributes on {geom_constraint} for {shape_name}")

                    pos = cmds.xform(temp_locator, q=True, t=True, ws=True)
                    cmds.move(pos[0], pos[1], pos[2], obj, a=True, ws=True)


                    norm_constraint = cmds.normalConstraint(target_surface, obj, aimVector=(0, 1, 0), upVector=(0, 0, 1))[0]
                    cmds.delete(norm_constraint, geom_constraint)


                    if self.ui_elements['translate']['checkbox'].isChecked():
                        t_vals = self._get_random_values_for_transform('translate')
                        cmds.move(t_vals['x'], t_vals['y'], t_vals['z'], obj, r=True, ws=True)
                    if self.ui_elements['rotate']['checkbox'].isChecked():
                        r_vals = self._get_random_values_for_transform('rotate')
                        cmds.rotate(r_vals['x'], r_vals['y'], r_vals['z'], obj, r=True, os=True)
                    if self.ui_elements['scale']['checkbox'].isChecked():
                        s_vals = self._get_random_values_for_transform('scale')
                        cmds.scale(s_vals['x'], s_vals['y'], s_vals['z'], obj, a=True)

                finally:
                    if temp_locator and cmds.objExists(temp_locator):
                        cmds.delete(temp_locator)
        except Exception as e:
            cmds.error(f"An error occurred during scatter: {e}")
        finally:
            cmds.undoInfo(closeChunk=True)
            print(f"Scatter and randomize complete for {len(objects_to_scatter)} objects on '{target_surface}'.")

    def _get_random_values_for_transform(self, transform_type):
        spin_boxes = self.ui_elements[transform_type]['spin_boxes']
        min_x = spin_boxes['min_x'].value(); max_x = spin_boxes['max_x'].value()
        min_y = spin_boxes['min_y'].value(); max_y = spin_boxes['max_y'].value()
        min_z = spin_boxes['min_z'].value(); max_z = spin_boxes['max_z'].value()
        return {
            'x': random.uniform(min_x, max_x),
            'y': random.uniform(min_y, max_y),
            'z': random.uniform(min_z, max_z)
        }

def show():
    global RANDOMIZER_TOOL_INSTANCE
    if RANDOMIZER_TOOL_INSTANCE:
        try:
            RANDOMIZER_TOOL_INSTANCE.close()
            RANDOMIZER_TOOL_INSTANCE.deleteLater()
        except:
            pass
    RANDOMIZER_TOOL_INSTANCE = RandomizerToolWindow()
    RANDOMIZER_TOOL_INSTANCE.show()
    return RANDOMIZER_TOOL_INSTANCE